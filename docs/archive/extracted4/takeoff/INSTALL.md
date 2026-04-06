# Takeoff Engine — Installation Guide

## What This Is

The takeoff engine turns Botwave's photo analysis from a raw text dump
into a structured bid pipeline:

Photo → LLM (structured JSON prompt) → Parsed line items → Tenant pricing applied → PDF bid document → Telegram delivery

## What Changes

One new file: `src/takeoff_engine.py` (788 lines)

It replaces the `handle_photo` function in `construction_master.py` with
a version that produces itemized materials, labor, and a downloadable PDF bid.

## Installation

### 1. Copy the file
```bash
cp src/takeoff_engine.py /path/to/botwave/src/takeoff_engine.py
```

### 2. Wire it into construction_master.py

Open `src/agents/construction_master.py` and make two changes:

**Add the import** (near the top, after other imports):
```python
from src.takeoff_engine import create_enhanced_photo_handler
```

**Replace the photo handler registration** (near the bottom, in `main()`):

Find this line:
```python
app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
```

Replace with:
```python
enhanced_photo = create_enhanced_photo_handler(db)
app.add_handler(MessageHandler(filters.PHOTO, enhanced_photo))
```

### 3. That's it

The old `handle_photo` function stays in the file (it just won't be called).
The new handler uses the same database, same tenant config, same LLM.

## What the Customer Sees

**Before (old handler):**
```
📸 Analyzing image...

[500 words of unstructured LLM text about what it sees]
```

**After (new handler):**
```
📸 Analyzing photo... building your takeoff estimate.

📋 Takeoff Estimate

Scope: Kitchen faucet replacement with supply line upgrade

📦 Materials: $387
  • Delta Leland Pull-Down Faucet: 1 each ($189)
  • 3/8" Compression Supply Lines: 2 each ($24)
  • Plumber's Putty: 1 each ($6)
  • Teflon Tape: 1 roll ($4)
  ...and 3 more items

👷 Labor: $190–$285
  • Remove existing faucet: 0.5–1.0hrs @ $95/hr
  • Install new faucet: 1.0–1.5hrs @ $95/hr
  • Test and cleanup: 0.5hrs @ $95/hr

──────────────────────────────
💰 Total Estimate: $731 – $852
📅 Timeline: 1–1 days
⚠️ Watch out for:
  • Check supply valve condition — may need replacement
  • Verify sink hole size matches new faucet

📄 [PDF BID DOCUMENT ATTACHED]
   [📋 Create Job from This]  [📤 Email to Customer]
```

Plus a professional PDF with the company name, itemized tables,
totals with markup, signature block — ready to hand to a homeowner.

## How the Engine Works

1. **Structured LLM prompt**: Instead of "analyze this photo", we send a
   system prompt that demands JSON output with specific fields (materials
   with quantities/costs, labor with hours/skill levels).

2. **Robust JSON parsing**: Handles markdown fences, preamble text, and
   malformed output. Falls back gracefully if parsing fails.

3. **Tenant pricing**: Materials get the tenant's markup percentage.
   Labor gets the tenant's configured rates (journeyman/apprentice/master).
   Overhead and profit margins are applied from tenant_config.

4. **PDF generation**: Uses ReportLab (already in requirements.txt) to
   produce a branded bid document with the tenant's company name, license
   number, itemized tables, totals, and a signature block.

## API Access

You can also use the engine from the dashboard API or any Python code:

```python
from src.takeoff_engine import TakeoffEngine
engine = TakeoffEngine(db)

result = engine.analyze_photo(
    tenant_id="t_abc123",
    image_b64=base64_encoded_image,
    caption="Kitchen sink leaking under cabinet",
)

# Structured data
print(result.total_low, result.total_high)
print(result.materials)  # List of MaterialLine objects
print(result.labor)      # List of LaborLine objects

# Generate PDF
pdf_path = engine.generate_bid_pdf(result)
```
