from dataclasses import dataclass


@dataclass(frozen=True)
class DomainProfile:
    name: str
    display_name: str
    common_entities: tuple[str, ...]
    indian_entities: tuple[str, ...]
    domain_entities: tuple[str, ...]


COMMON_ENTITIES = ("PERSON", "LOCATION", "EMAIL")
INDIAN_ENTITIES = ("PAN", "AADHAAR", "POSSIBLE_AADHAAR", "PHONE", "UPI", "BANK_ACCOUNT")

DOMAIN_PROFILES: dict[str, DomainProfile] = {
    "fintech": DomainProfile(
        name="fintech",
        display_name="Fintech",
        common_entities=COMMON_ENTITIES,
        indian_entities=INDIAN_ENTITIES,
        domain_entities=("IFSC",),
    ),
    "healthcare": DomainProfile(
        name="healthcare",
        display_name="Healthcare",
        common_entities=COMMON_ENTITIES,
        indian_entities=INDIAN_ENTITIES,
        domain_entities=("PATIENT_ID", "MEDICAL_RECORD_NUMBER", "HEALTH_INSURANCE_ID"),
    ),
    "general_support": DomainProfile(
        name="general_support",
        display_name="General Customer Support",
        common_entities=COMMON_ENTITIES,
        indian_entities=INDIAN_ENTITIES,
        domain_entities=("CUSTOMER_ID", "ORDER_ID"),
    ),
}

DEFAULT_DOMAIN = "fintech"


def get_domain_profile(domain: str) -> DomainProfile:
    profile = DOMAIN_PROFILES.get(domain)
    if profile is None:
        supported = ", ".join(sorted(DOMAIN_PROFILES.keys()))
        raise ValueError(f"Unsupported domain '{domain}'. Supported domains: {supported}")
    return profile
