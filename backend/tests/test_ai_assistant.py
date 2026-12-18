"""Tests for the AI assistant (WP5). The real AI is never called: we use a fake client."""
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from app.core.config import Settings
from app.services import ai_assistant

LEAFLET = (
    "Paracetamol relieves mild pain and fever. "
    "Adults: the leaflet says 1 tablet every 6 hours, no more than 4 tablets in 24 hours. "
    "Do not use with other medicines that contain paracetamol. "
    "Ask your doctor before use if you are pregnant."
)


# ---------------------------------------------------------------- helpers

def use_key(monkeypatch, key="test-key"):
    """Pretend LLM_API_KEY is set in .env."""
    monkeypatch.setattr(ai_assistant, "get_settings", lambda: Settings(llm_api_key=key))


class FakeClient:
    """Stands in for anthropic.Anthropic and records what we send."""
    last_request: dict = {}
    reply = SimpleNamespace(stop_reason="end_turn",
                            content=[SimpleNamespace(type="text", text="The leaflet says ...")])
    error: Exception | None = None

    def __init__(self, **kwargs):
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        FakeClient.last_request = kwargs
        if FakeClient.error:
            raise FakeClient.error
        return FakeClient.reply


@pytest.fixture
def fake_ai(monkeypatch):
    FakeClient.last_request = {}
    FakeClient.error = None
    FakeClient.reply = SimpleNamespace(
        stop_reason="end_turn", content=[SimpleNamespace(type="text", text="The leaflet says ...")])
    monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    use_key(monkeypatch)
    return FakeClient


def api_error(status: int) -> anthropic.APIStatusError:
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return anthropic.APIStatusError("boom", response=httpx.Response(status, request=req), body=None)


# ---------------------------------------------------------------- safety rules (no AI needed)

@pytest.mark.parametrize("q", ["I think I took an overdose", "my friend has chest pain",
                               "I'm having a severe allergic reaction"])
def test_emergency_goes_to_112(q):
    r = ai_assistant.ask("Paracetamol", LEAFLET, q)
    assert r.is_emergency and "112" in r.answer and r.source == "safety_rule"


@pytest.mark.parametrize("q", ["Do I have the flu?", "What is wrong with me?",
                               "Can you diagnose my headache?"])
def test_refuses_diagnosis(q, fake_ai):
    r = ai_assistant.ask("Paracetamol", LEAFLET, q)
    assert r.answer == ai_assistant.DIAGNOSIS_RESPONSE
    assert fake_ai.last_request == {}  # the AI was not even asked


@pytest.mark.parametrize("q", ["What dose should I take?", "How many can I take a day?",
                               "Can I take a double dose?", "Is 20 mg ok?"])
def test_no_dosing_for_controlled_medicine(q, fake_ai):
    r = ai_assistant.ask("Controlled Med", "Prescription only.", q, is_controlled=True)
    assert "pharmacist" in r.answer and "prescri" in r.answer
    assert r.source == "safety_rule"
    assert fake_ai.last_request == {}


def test_controlled_medicine_non_dose_question_still_answered(fake_ai):
    r = ai_assistant.ask("Controlled Med", "Store below 25 C.", "How should I store it?",
                         is_controlled=True)
    assert r.source == "ai"


def test_missing_leaflet():
    r = ai_assistant.ask("Mystery", "   ", "What is it for?")
    assert "pharmacist" in r.answer and r.source == "safety_rule"


# ---------------------------------------------------------------- offline fallback

def test_no_key_uses_offline_answer_from_leaflet():
    r = ai_assistant.ask("Paracetamol", LEAFLET, "Can I use it if I am pregnant?")
    assert r.source == "offline"
    assert "pregnant" in r.answer          # picked the matching leaflet sentence
    assert "pharmacist" in r.answer


@pytest.mark.parametrize("err", [api_error(500), api_error(401), api_error(429),
                                 anthropic.APIConnectionError(request=httpx.Request("POST", "https://x"))])
def test_ai_errors_fall_back_to_offline(fake_ai, err):
    fake_ai.error = err
    r = ai_assistant.ask("Paracetamol", LEAFLET, "What is it for?")
    assert r.source == "offline" and "leaflet" in r.answer


def test_ai_refusal_falls_back_to_offline(fake_ai):
    fake_ai.reply = SimpleNamespace(stop_reason="refusal", content=[])
    r = ai_assistant.ask("Paracetamol", LEAFLET, "What is it for?")
    assert r.source == "offline"


# ---------------------------------------------------------------- what we send to the AI

def test_ai_answer_and_request_contents(fake_ai):
    r = ai_assistant.ask("Paracetamol", LEAFLET, "What is it for?")
    assert r.source == "ai" and r.answer == "The leaflet says ..."

    req = fake_ai.last_request
    assert req["model"] == "claude-opus-5-5"
    assert LEAFLET in req["system"]                    # grounded in the leaflet
    assert "Never diagnose" in req["system"]           # strict rules are in the prompt
    assert req["messages"] == [{"role": "user", "content": "What is it for?"}]  # only the question


# ---------------------------------------------------------------- through the API endpoint

def test_endpoint_returns_source_and_disclaimer(client, customer):
    r = client.post("/assistant/ask", headers=customer, json={"product_id": 1, "question": "How often?"})
    body = r.json()
    assert r.status_code == 200
    assert body["disclaimer"] == ai_assistant.DISCLAIMER
    assert body["source"] == "offline"
    assert "6 hours" in body["answer"]


def test_endpoint_blocks_controlled_dose_question(client, customer):
    r = client.post("/assistant/ask", headers=customer,
                    json={"product_id": 2, "question": "How much can I take?"})
    assert r.json()["source"] == "safety_rule"
    assert "prescription medicine" in r.json()["answer"]


def test_endpoint_with_ai(client, customer, fake_ai):
    r = client.post("/assistant/ask", headers=customer, json={"product_id": 1, "question": "What is it for?"})
    assert r.json()["source"] == "ai"


def test_endpoint_requires_login(client):
    assert client.post("/assistant/ask", json={"product_id": 1, "question": "Hi there"}).status_code == 401


# ---------------------------------------------------------------- follow-up questions, status, key

def test_follow_up_question_sends_earlier_turns(fake_ai):
    history = [ai_assistant.Turn("What is it for?", "Pain and fever.")]
    ai_assistant.ask("Paracetamol", LEAFLET, "And for children?", history=history)
    assert fake_ai.last_request["messages"] == [
        {"role": "user", "content": "What is it for?"},
        {"role": "assistant", "content": "Pain and fever."},
        {"role": "user", "content": "And for children?"},
    ]


def test_history_is_limited(fake_ai):
    history = [ai_assistant.Turn(f"q{i}", f"a{i}") for i in range(9)]
    ai_assistant.ask("Paracetamol", LEAFLET, "last one", history=history)
    msgs = fake_ai.last_request["messages"]
    assert len(msgs) == 2 * ai_assistant.MAX_HISTORY_TURNS + 1
    assert msgs[0]["content"] == "q5"


def test_safety_rules_still_win_in_a_follow_up(fake_ai):
    history = [ai_assistant.Turn("What is it for?", "Pain and fever.")]
    r = ai_assistant.ask("Paracetamol", LEAFLET, "I took too many pills", history=history)
    assert r.is_emergency and fake_ai.last_request == {}


def test_endpoint_accepts_history(client, customer, fake_ai):
    r = client.post("/assistant/ask", headers=customer, json={
        "product_id": 1, "question": "And for children?",
        "history": [{"question": "What is it for?", "answer": "Pain and fever."}]})
    assert r.status_code == 200 and r.json()["source"] == "ai"
    assert len(fake_ai.last_request["messages"]) == 3


def test_status_endpoint_offline_and_on(client, monkeypatch):
    assert client.get("/assistant/status").json() == {"mode": "offline", "model": None}
    use_key(monkeypatch)
    body = client.get("/assistant/status").json()
    assert body == {"mode": "ai", "model": "claude-opus-5-5"}
    assert "test-key" not in str(body)  # the key is never sent to the browser


@pytest.mark.parametrize("pasted", ['sk-ant-abc', ' sk-ant-abc ', '"sk-ant-abc"', '“sk-ant-abc”'])
def test_pasted_key_is_cleaned(pasted):
    assert Settings(llm_api_key=pasted).llm_api_key == "sk-ant-abc"


# ---------------------------------------------------------------- answers beyond the leaflet

def test_prompt_allows_general_knowledge_but_marks_it(fake_ai):
    ai_assistant.ask("Paracetamol", LEAFLET, "How much can a 7 year old take?")
    system = fake_ai.last_request["system"]
    assert "general, well-established" in system and "Don't keep saying" in system
    assert "Prescription medicine: no" in system


def test_prescription_flag_reaches_the_prompt(fake_ai):
    ai_assistant.ask("Antibiotic", "Prescription only.", "What is it for?", is_controlled=True)
    assert "Prescription medicine: yes" in fake_ai.last_request["system"]


# ---------------------------------------------------------------- site-wide chat

def reply_text(fake_ai, text):
    fake_ai.reply = SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)])


def test_split_products_keeps_only_real_ids():
    text, ids = ai_assistant.split_products("Try ibuprofen.\nPRODUCTS: 4, 99, 4, 1", {1, 4})
    assert text == "Try ibuprofen." and ids == [4, 1]


def test_chat_with_ai_suggests_catalogue_products(client, customer, fake_ai):
    reply_text(fake_ai, "For a headache, paracetamol usually helps.\nPRODUCTS: 1")
    r = client.post("/assistant/chat", headers=customer, json={"message": "I have a headache, what can I take?"})
    body = r.json()
    assert r.status_code == 200 and body["source"] == "ai"
    assert "PRODUCTS" not in body["answer"]
    assert [p["id"] for p in body["products"]] == [1]
    assert body["products"][0]["name"] and "price" in body["products"][0]
    system = fake_ai.last_request["system"]
    assert "<catalogue>" in system and "id 1:" in system   # the shop's medicines are in the prompt
    assert "Never diagnose" in system


def test_chat_hidden_products_are_not_in_the_prompt(client, customer, pharmacist, fake_ai):
    client.patch("/seller/products/1", headers=pharmacist, json={"is_active": False})
    reply_text(fake_ai, "Here you go.\nPRODUCTS: 1")
    body = client.post("/assistant/chat", headers=customer, json={"message": "anything for pain?"}).json()
    assert "id 1:" not in fake_ai.last_request["system"] and body["products"] == []


def test_chat_safety_rules_first(client, customer, fake_ai):
    r = client.post("/assistant/chat", headers=customer, json={"message": "my dad has chest pain"}).json()
    assert r["is_emergency"] and "112" in r["answer"] and fake_ai.last_request == {}
    r = client.post("/assistant/chat", headers=customer, json={"message": "do I have the flu?"}).json()
    assert r["source"] == "safety_rule"


def test_chat_offline_finds_products_by_words(client, customer):
    body = client.post("/assistant/chat", headers=customer, json={"message": "something with paracetamol"}).json()
    assert body["source"] == "offline"
    assert body["products"] and body["disclaimer"]


def test_chat_requires_login(client):
    assert client.post("/assistant/chat", json={"message": "hello there"}).status_code == 401


def test_chat_ai_error_falls_back(client, customer, fake_ai):
    fake_ai.error = api_error(500)
    body = client.post("/assistant/chat", headers=customer, json={"message": "paracetamol for fever?"}).json()
    assert body["source"] == "offline"



@pytest.mark.parametrize("q", ["Is Rivotril used for seizures?", "Do I have to take it with food?",
                               "What helps a mild allergy?"])
def test_normal_questions_are_not_blocked(q, fake_ai):
    r = ai_assistant.ask("Paracetamol", LEAFLET, q)
    assert r.source == "ai" and not r.is_emergency
