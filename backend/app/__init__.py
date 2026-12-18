# Allow e-mail addresses ending in ".test" (like the demo accounts admin@epharma.test), so the admin can
# create demo staff accounts with them. Other reserved names (localhost, .invalid ...) stay refused.
import email_validator as _ev

_ev.SPECIAL_USE_DOMAIN_NAMES = [d for d in _ev.SPECIAL_USE_DOMAIN_NAMES if d != "test"]
