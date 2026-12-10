# Projekt: RAG-tjänst för svensk konsumenträtt

> Status: steg 3 klart för sökning (hit@5 0.80). Svarsmåtten väntar på första betalda körningen. Nästa: steg 4, frontend.

## Valt projekt

En liten RAG-tjänst där man laddar upp svenska konsumentlagar, ställer frågor och får svar som bara bygger på lagtexten, med klickbara källhänvisningar till rätt avsnitt. Fokus ligger på att svarskvaliteten är mätt, inte på ett snyggt chattgränssnitt.

CV-rad när det är klart:
"Byggde en RAG-tjänst i Python/FastAPI och React/TypeScript med pgvector, källhänvisningar och en utvärderingssvit som mäter sök- och svarskvalitet."

## Målgrupp

En vanlig konsument som undrar vad som gäller vid ett köp, till exempel ångerrätt vid nätköp, reklamation eller en hantverkare som är försenad. Tjänsten ger ingen juridisk rådgivning, och det ska stå tydligt i gränssnittet.

## Dokument

Svenska lagar. Lagar och andra författningar är inte upphovsrättsskyddade (9 § upphovsrättslagen). Texterna hämtas från riksdagen.se. SFS-numren ska kontrolleras där innan de laddas ner.

1. Konsumentköplagen (2022:260)
2. Lag om distansavtal och avtal utanför affärslokaler (2005:59)
3. Konsumenttjänstlagen (1985:716)
4. Eventuellt en fjärde lag om utvärderingen behöver det. Beslutas i steg 3.

Konsumentverkets och ARN:s vägledningstexter används inte. Vi har inte kontrollerat vad som gäller för att använda dem.

## Ingår

- Uppladdning av PDF och text, uppdelning i chunkar (fast storlek + överlapp, med sida/offset sparad), embeddings och lagring i PostgreSQL + pgvector
- `POST /ask`: vektorsökning, prompt som bara får använda de hämtade avsnitten, svaret "hittades inte i dokumenten" när det saknas, och källhänvisningar
- Utvärderingssvit: 25–30 frågor med facit, varav minst 5 som saknar svar. Mått: hit@k, källornas korrekthet, förankring via en LLM-bedömare och korrekt vägran. Minst två inställningar jämförs.
- React + TypeScript-frontend: uppladdning, dokumentlista, frågefält och svar med klickbara källor
- CI (GitHub Actions), Dockerfile och `docker compose up`, README med riktiga mätvärden

## Ingår inte

- Inloggning, användarkonton, flera kunder, betalning
- Juridisk rådgivning eller påståenden om att svaren är juridiskt korrekta
- Påståenden om produktionsskala
- Agentramverk som LangChain
- Driftsättning på AWS, som blir ett eget projekt senare

## Kostnad

Målet är nästan noll kronor.

- Embeddings körs lokalt med en flerspråkig modell. Ingen API-nyckel behövs. Exakt modell beslutas i en ADR i steg 1.
- Claude (billigaste lämpliga modellen) används bara för att generera svar och för LLM-bedömaren. Budget: befintliga ca 4 USD. Varje full utvärderingskörning loggar ungefärligt antal tokens.
- CI anropar inga betal-API:er. Det kör bara deterministiska mått (hit@k) och tester med mockade klienter. Hela utvärderingen körs manuellt.

## Hur vi vet att det är klart

- [ ] En främling kan klona repot, lägga in en Anthropic-nyckel och köra `docker compose up` på under 10 minuter
- [ ] Ett kommando (`python -m eval.run`) ger en tabell med alla fyra mått, sparad i `eval/results/`
- [ ] README visar den riktiga tabellen från en sparad körning och en ADR som förklarar vilken inställning som vann
- [ ] CI är grön: ruff, typkontroll, pytest, snabb utvärdering, Docker-bygge, Playwright-test
- [ ] Jag kan svara på intervjufrågorna i projektbeskrivningen utan att titta i koden
