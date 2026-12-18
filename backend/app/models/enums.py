import enum


class Role(str, enum.Enum):
    CUSTOMER = "customer"
    PHARMACIST = "pharmacist"
    ADMIN = "admin"


class OrderStatus(str, enum.Enum):
    # Cart had no controlled items: goes straight to payment.
    READY_FOR_PAYMENT = "READY_FOR_PAYMENT"
    # Cart had at least one controlled item: payment is locked (FR4).
    AWAITING_PRESCRIPTION = "AWAITING_PRESCRIPTION"
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PAID = "PAID"  # paid by card
    # Customer chose cash on delivery: confirmed and ready to ship, paid to the courier.
    CONFIRMED_COD = "CONFIRMED_COD"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"


class PaymentMethod(str, enum.Enum):
    CARD = "CARD"
    CASH_ON_DELIVERY = "CASH_ON_DELIVERY"


class PrescriptionStatus(str, enum.Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ImportStatus(str, enum.Enum):
    SUBMITTED = "SUBMITTED"
    IN_PROGRESS = "IN_PROGRESS"
    FULFILLED = "FULFILLED"
    REJECTED = "REJECTED"


class PharmacyStatus(str, enum.Enum):
    # A pharmacist applied and sent documents: an admin must check them first.
    PENDING = "PENDING"
    APPROVED = "APPROVED"  # verified: the store is open and can sell
    REJECTED = "REJECTED"  # documents not accepted (the admin writes why); can apply again
    SUSPENDED = "SUSPENDED"  # was approved, now closed by an admin
