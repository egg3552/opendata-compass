# Representative research brief

> Static illustration generated from the version-controlled fixture snapshot and deterministic
> ranker on 2026-07-23. It is not a live MCP result or proof of DataHub write-back. A running
> DataHub instance may return a different candidate set and order.

## Original question

I need country-level renewable energy and carbon emissions data from 2000 onwards via API.

## Extracted requirements

- **Core subject:** renewable energy carbon emissions
- **Keywords:** renewable, energy, carbon, emissions
- **Time range:** 2000 onwards
- **Preferred formats:** API
- **Granularity:** Country
- **Intended use:** Country-level renewable-energy and emissions comparison

## Recommended datasets

### 1. CO2 emissions (metric tons per capita) — 79/100

- **DataHub URN:** `urn:li:dataset:(urn:li:dataPlatform:opendata,world-bank-open-data.en.atm.co2e.pc,PROD)`
- **Provider:** Global Carbon Project via World Bank
- **Source:** <https://data.worldbank.org/indicator/EN.ATM.CO2E.PC>
- **Why it matches:** This dataset matches carbon and emissions; covers countries and economies
  globally; is available through an API; and is published by Global Carbon Project via World
  Bank.
- **Limitations:** Coverage varies by economy and must be verified at the source.

### 2. Renewable energy consumption (% of total final energy consumption) — 74/100

- **DataHub URN:** `urn:li:dataset:(urn:li:dataPlatform:opendata,world-bank-open-data.eg.fec.rnew.zs,PROD)`
- **Provider:** IEA, IRENA and UN Statistics Division via World Bank
- **Source:** <https://data.worldbank.org/indicator/EG.FEC.RNEW.ZS>
- **Why it matches:** This dataset matches renewable energy; covers countries and economies
  globally; is available through an API; and is published through the World Bank.
- **Limitations:** Coverage varies by economy and must be verified at the source.

### 3. Access to electricity (% of population) — 72/100

- **DataHub URN:** `urn:li:dataset:(urn:li:dataPlatform:opendata,world-bank-open-data.eg.elc.accs.zs,PROD)`
- **Provider:** World Bank Sustainable Energy for All database
- **Source:** <https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS>
- **Why it matches:** This dataset provides country-level energy context, covers countries and
  economies globally, and is available through an API.
- **Limitations:** It measures electricity access, not renewable generation or carbon emissions;
  use it only as contextual data. Coverage varies by economy.

## Provenance

The real application builds this brief only from metadata returned by the DataHub MCP server and
writes it back through MCP `save_document` after explicit user action. This static file exists so
judges can inspect representative output without running the stack.
