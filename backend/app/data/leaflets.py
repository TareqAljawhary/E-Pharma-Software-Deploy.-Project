"""Fuller patient-leaflet texts for the 15 demo medicines.

The AI assistant answers ONLY from these texts, so the more a leaflet covers, the more
questions it can answer. They are short summaries written for this student project from
the usual contents of these leaflets. They are NOT the official leaflets and must not be
used as medical advice.
"""

LEAFLETS: dict[str, str] = {
    "Panado Paracetamol 500 mg Tablets": """What it is for: Paracetamol relieves mild to moderate pain (headache, toothache, period pain, muscle aches) and lowers fever, for example with a cold or flu.
How to take it: Adults and children over 12: 1-2 tablets every 4-6 hours with water, with or without food. Do not take more than 8 tablets (4 g) in 24 hours. Leave at least 4 hours between doses.
Do not take it: if you are allergic to paracetamol, or together with other medicines that contain paracetamol (many cold and flu products do).
Warnings: Taking too much can seriously damage the liver, even if you feel well. Ask a doctor first if you have liver or kidney problems, drink alcohol regularly, or weigh less than 50 kg. Do not use for more than 3 days for fever or 5 days for pain without asking a doctor.
Pregnancy and breastfeeding: It can be used at the lowest dose for the shortest time; ask your doctor or pharmacist first.
Alcohol: Avoid drinking a lot of alcohol while taking paracetamol.
Side effects: Rare. Stop and get help if you get a skin rash, swelling or breathing problems.
Storage: Below 25°C, out of the reach of children.""",

    "Vigantol Vitamin D3 Oral Drops 10 ml": """What it is for: Vitamin D3 (cholecalciferol) helps the body absorb calcium and keeps bones and teeth healthy. It is used to prevent and treat vitamin D deficiency, for example in babies, older people and people who get little sun.
How to take it: Take the number of drops your doctor or pharmacist advises, once a day. Put the drops on a spoon (for babies, a spoon of milk) or take them with food. Hold the bottle upright to count the drops.
Do not take it: if you have high calcium levels in your blood or urine, or if you are allergic to any of its ingredients.
Warnings: Do not take extra vitamin D from other products without asking. Taking too much for a long time can raise calcium levels (signs: nausea, thirst, passing a lot of urine, constipation). Tell your doctor if you have kidney stones or kidney disease.
Pregnancy and breastfeeding: Only the dose recommended by your doctor.
Side effects: Uncommon at normal doses.
Storage: Below 25°C. After opening, use within 6 months. Keep out of the reach of children.""",

    "Rivotril 0.5 mg Tablets": """What it is for: Rivotril contains clonazepam, a benzodiazepine. It is a prescription medicine used for certain types of epilepsy (seizures) and panic disorder.
How to take it: Only exactly as your doctor prescribed. Swallow the tablet with water. Do not stop suddenly: your doctor will lower the dose slowly, because stopping suddenly can cause withdrawal symptoms or seizures.
Do not take it: if you are allergic to benzodiazepines, or have severe breathing problems, sleep apnoea, severe liver disease or myasthenia gravis.
Warnings: It can be habit-forming (dependence), especially with long use. It makes you sleepy and slows reactions: do not drive or use machines until you know how it affects you. Do not drink alcohol. Tell your doctor about all other medicines, especially opioid painkillers, sleeping pills and antidepressants, because together they can dangerously slow breathing. Tell your doctor if you have low mood or thoughts of harming yourself.
Pregnancy and breastfeeding: Talk to your doctor before taking it.
Side effects: Drowsiness, tiredness, dizziness, poor coordination, memory problems.
Storage: Below 30°C, out of the reach of children. This is a controlled medicine: keep it safe and never share it.""",

    "Ibalgin Rapidcaps 400 mg Soft Capsules": """What it is for: Ibuprofen is an anti-inflammatory painkiller (NSAID) for headache, migraine, toothache, period pain, back and muscle pain, and fever. The soft capsules work quickly.
How to take it: Adults and children over 12: 1 capsule, then if needed 1 capsule every 6-8 hours. Do not take more than 3 capsules (1200 mg) in 24 hours. Swallow with water, preferably with or after food.
Do not take it: if you have or had a stomach ulcer or bleeding, severe heart, liver or kidney failure, if aspirin or other painkillers have caused asthma or allergy, or in the last 3 months of pregnancy.
Warnings: Ask a pharmacist or doctor first if you have asthma, high blood pressure, heart or kidney problems, or take blood thinners, steroids or other painkillers. Do not take with other NSAIDs. Use the lowest dose for the shortest time: no more than 3 days for fever or 5 days for pain without a doctor.
Alcohol: Avoid it; it increases the risk of stomach bleeding.
Side effects: Stomach pain, heartburn, nausea. Stop and get help if you have black stools, vomit blood, or get a rash or swelling.
Storage: Below 25°C, out of the reach of children.""",

    "Algofren Ibuprofen 100 mg/5 ml Syrup": """What it is for: Children's ibuprofen syrup for fever and mild to moderate pain (teething, earache, sore throat, pain after vaccination).
How to take it: The dose depends on the child's weight and age. Always use the measuring syringe in the box and follow the table on the leaflet: usually 3 doses a day, 6-8 hours apart. Shake the bottle well. Give with food or milk.
Do not give it: to babies under 3 months or under 5 kg, or if the child has a stomach ulcer, is dehydrated (vomiting or diarrhoea and not drinking), or is allergic to ibuprofen or aspirin.
Warnings: Ask a pharmacist or doctor first if the child has asthma, chickenpox, or kidney, liver or heart problems. Do not give with other ibuprofen products. See a doctor if fever lasts more than 3 days or the child gets worse.
Side effects: Stomach ache, nausea. Stop and get help if the child gets a rash, swelling or breathing problems.
Storage: Below 25°C. After opening, use within 6 months. Keep out of the reach of children.""",

    "Aerius 5 mg Tablets": """What it is for: Desloratadine is an antihistamine. It relieves hay fever and allergic rhinitis (sneezing, runny or itchy nose, itchy eyes) and hives (itchy skin rash).
How to take it: Adults and children over 12: 1 tablet once a day, with or without food. Swallow with water.
Do not take it: if you are allergic to desloratadine or loratadine.
Warnings: Tell your doctor if you have severe kidney problems or a history of seizures. It rarely causes drowsiness, but if you feel sleepy do not drive.
Alcohol: It does not usually add to the effect of alcohol, but take care.
Pregnancy and breastfeeding: Not recommended; ask your doctor.
Side effects: Tiredness, dry mouth, headache (uncommon).
Storage: Below 30°C in the original package, out of the reach of children.""",

    "Anefrin Oxymetazoline 0.05% Nasal Spray": """What it is for: Oxymetazoline is a decongestant nasal spray. It quickly unblocks a stuffy nose during colds, sinusitis and hay fever.
How to use it: Adults and children over 6: 1-2 sprays in each nostril, up to twice a day (about every 10-12 hours). Blow your nose first. Wipe the nozzle after use. Do not share the spray with others.
Do not use it: for more than 3 days in a row, because the stuffiness can come back worse (rebound congestion). Do not use if you have dry inflammation of the nose, after brain or nose surgery, or have narrow-angle glaucoma.
Warnings: Ask a doctor first if you have high blood pressure, heart disease, diabetes, an overactive thyroid or prostate problems, or take antidepressants (MAO inhibitors).
Pregnancy and breastfeeding: Ask your doctor before use.
Side effects: Burning or dryness in the nose, sneezing.
Storage: Below 25°C. Use within 12 months of opening. Keep out of the reach of children.""",

    "Strepsils Honey & Lemon Lozenges": """What it is for: Antiseptic lozenges that relieve the pain and discomfort of a sore throat.
How to take it: Adults and children over 6: let 1 lozenge dissolve slowly in the mouth every 2-3 hours. Do not take more than 12 lozenges in 24 hours. Do not chew or swallow whole.
Do not take it: if you are allergic to any of the ingredients. Not suitable for children under 6.
Warnings: Contains sugars (glucose and sucrose): take this into account if you have diabetes. See a doctor if the sore throat lasts more than 3 days, or comes with high fever, headache, nausea or vomiting.
Pregnancy and breastfeeding: Ask your pharmacist before use.
Side effects: Rarely, a sore tongue or mouth irritation.
Storage: Below 25°C, out of the reach of children.""",

    "Celaskon Vitamin C 500 mg Long Effect Capsules": """What it is for: Vitamin C (ascorbic acid) supports the immune system and helps the body absorb iron. It is used when the body needs more vitamin C, for example during colds or with a poor diet.
How to take it: Adults and children over 12: 1 capsule a day, swallowed whole with water. The capsule releases vitamin C slowly over the day.
Do not take it: if you have kidney stones (oxalate stones) or a condition with too much iron in the body.
Warnings: High doses may give stomach upset or diarrhoea. Vitamin C can change the results of some blood and urine tests (such as glucose tests): tell the lab you take it.
Pregnancy and breastfeeding: Normal doses are usually fine; ask your pharmacist.
Side effects: Rarely stomach upset or diarrhoea.
Storage: Below 25°C, dry, out of the reach of children.""",

    "Diclofenac Duo 75 mg Capsules": """What it is for: Diclofenac is an anti-inflammatory painkiller (NSAID). It is a prescription medicine for pain and swelling in joints, muscles and the back, including arthritis.
How to take it: Exactly as your doctor prescribed, usually 1 capsule once or twice a day. Swallow whole with water during or after a meal. Do not chew.
Do not take it: if you have a stomach ulcer or bleeding, severe heart, liver or kidney failure, heart disease or a past stroke, if NSAIDs have caused asthma or allergy, or in the last 3 months of pregnancy.
Warnings: Do not take with other painkillers like ibuprofen or aspirin. Tell your doctor if you have high blood pressure, asthma, or take blood thinners, steroids or antidepressants. It can raise the risk of heart attack and stroke, especially at high doses or with long use.
Alcohol: Avoid it; it increases the risk of stomach bleeding.
Side effects: Stomach pain, heartburn, nausea, diarrhoea, headache, dizziness. Stop and get help for black stools, vomiting blood, chest pain or swelling of the face.
Storage: Below 25°C, out of the reach of children.""",

    "Bepanthen Eye & Nose Ointment": """What it is for: Dexpanthenol 5% ointment soothes and helps heal dry, cracked or irritated skin around the eyes and inside the nose, for example after a cold or in dry air.
How to use it: Apply a thin layer 2-3 times a day. For the nose, put a small amount inside each nostril with a clean finger or cotton bud. Wash your hands before and after.
Do not use it: if you are allergic to dexpanthenol or any ingredient.
Warnings: For external use only. Do not swallow. Do not use on deep or infected wounds; see a doctor if the skin does not improve within a week.
Pregnancy and breastfeeding: It can be used.
Side effects: Very rarely skin allergy (itching, redness).
Storage: Below 25°C. Use within 6 months of opening. Keep out of the reach of children.""",

    "Dolgit Ibuprofen 5% Cream": """What it is for: Ibuprofen cream relieves pain and swelling of muscles and joints: sprains, strains, back pain and sports injuries.
How to use it: Adults and children over 14: rub a thin layer (a strip of 4-10 cm) gently into the painful area up to 3 times a day. Wash your hands after use, unless the hands are being treated. Do not use for more than 2 weeks without a doctor.
Do not use it: on broken skin, wounds, eczema or near the eyes and mouth, or if ibuprofen or aspirin causes asthma or allergy, or in the last 3 months of pregnancy.
Warnings: Do not cover with a tight bandage. Avoid strong sunlight on the treated skin.
Side effects: Skin redness, itching or burning. Stop if you get a rash.
Storage: Below 25°C, out of the reach of children.""",

    "Omeprazol Actavis 20 mg Capsules": """What it is for: Omeprazole is a proton pump inhibitor that reduces stomach acid. It is a prescription medicine for heartburn and acid reflux, stomach and duodenal ulcers, and with antibiotics to treat Helicobacter pylori infection.
How to take it: Exactly as your doctor prescribed, usually 1 capsule once a day, in the morning before a meal. Swallow whole with water; do not chew or crush.
Do not take it: if you are allergic to omeprazole or similar medicines, or take nelfinavir (an HIV medicine).
Warnings: Tell your doctor if you lose weight without reason, have trouble swallowing, vomit blood or have black stools. Long use can lower magnesium and vitamin B12 and slightly raise the risk of bone fractures. Tell your doctor about other medicines, especially clopidogrel, warfarin and some antifungals.
Pregnancy and breastfeeding: Ask your doctor.
Side effects: Headache, stomach pain, diarrhoea, constipation, nausea, wind.
Storage: Below 25°C in the original package, out of the reach of children.""",

    "Amoxicillin 500 mg Capsules": """What it is for: Amoxicillin is a penicillin antibiotic. It is a prescription medicine that treats bacterial infections such as ear, throat, chest, urinary and dental infections. It does not work for colds or flu caused by viruses.
How to take it: Exactly as your doctor prescribed, usually 1 capsule 3 times a day, spread evenly over the day, with or without food. Finish the whole course even if you feel better, so the infection does not come back.
Do not take it: if you are allergic to penicillin or have had a serious allergic reaction to other antibiotics.
Warnings: Tell your doctor if you have glandular fever, kidney problems, or take warfarin or methotrexate. Contact a doctor if you get severe or bloody diarrhoea.
Contraceptive pill: Ask your doctor; severe diarrhoea or vomiting can reduce how well the pill works.
Side effects: Diarrhoea, nausea, skin rash. Stop and get help at once if you get swelling of the face or throat, or difficulty breathing.
Storage: Below 25°C, out of the reach of children.""",

    "Agen 5 mg Tablets": """What it is for: Amlodipine is a calcium channel blocker. It is a prescription medicine that lowers high blood pressure and helps prevent chest pain (angina).
How to take it: Exactly as your doctor prescribed, usually 1 tablet once a day at the same time, with or without food. Keep taking it even if you feel well; do not stop without asking your doctor.
Do not take it: if you are allergic to amlodipine, have very low blood pressure, shock, a severe narrowing of the heart valve (aortic stenosis) or heart failure after a heart attack.
Warnings: Tell your doctor about other medicines, especially simvastatin, some antibiotics and antifungals, and HIV medicines.
Grapefruit: Do not eat grapefruit or drink grapefruit juice; it can increase the effect of amlodipine.
Pregnancy and breastfeeding: Ask your doctor.
Side effects: Swollen ankles, headache, flushing, tiredness, dizziness, palpitations.
Storage: Below 30°C, out of the reach of children.""",
}
