import hashlib
import re

from datahub.emitter.mce_builder import make_dataset_urn


def stable_dataset_urn(source_portal: str, source_id: str) -> str:
    portal = re.sub(r"[^a-z0-9]+", "-", source_portal.casefold()).strip("-")
    identifier = re.sub(r"[^a-z0-9._-]+", "-", source_id.casefold()).strip("-")
    if len(identifier) > 180:
        digest = hashlib.sha256(identifier.encode()).hexdigest()[:16]
        identifier = f"{identifier[:160]}-{digest}"
    if not identifier:
        identifier = hashlib.sha256(source_id.encode()).hexdigest()[:20]
    return make_dataset_urn(platform="opendata", name=f"{portal}.{identifier}", env="PROD")
