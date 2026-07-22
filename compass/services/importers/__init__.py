from compass.services.importers.catalogues import (
    DataGovUKImporter,
    FixturesImporter,
    USDataGovImporter,
    WorldBankImporter,
)

IMPORTERS = {
    "fixtures": FixturesImporter,
    "data-gov-uk": DataGovUKImporter,
    "us-data-gov": USDataGovImporter,
    "world-bank": WorldBankImporter,
}

__all__ = ["IMPORTERS"]
