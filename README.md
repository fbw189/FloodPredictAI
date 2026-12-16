# FloodPredictAI (Local ML Edition)

Weather-based urban flood risk assessment for Jakarta neighbourhoods, powered by a locally trained Random Forest model (no external LLM/Gemini API required).

## Features
- **Flood risk score** from rainfall forecast, regional hazard index, terrain, distance to waterways and past flood reports, shown as a water-level gauge.
- **Why this score**: plain-language explanation of the main risk drivers.
- **What to do**: a mitigation and response plan matched to the risk level and the location's conditions:
  - Next 24 hours: step-by-step action timeline
  - Before: mitigation and preparedness
  - During: response while water is rising
  - After: recovery, cleaning and health (leptospirosis, dengue)
  - Daily activities: what is fine, needs care, or should be avoided today
  - Go-bag checklist and Indonesian emergency numbers
- **AI model analysis**: second opinion from the local Random Forest model.

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit app and page layout |
| `ui.py` | Visual theme (CSS, gradients, fonts) and HTML components |
| `mitigation.py` | Rule-based mitigation, response and activity planner |
| `scoring.py` | Weighted rule-based risk score |
| `local_analyzer.py` | Random Forest prediction and analysis |
| `weather.py`, `elevation.py`, `overpass.py`, `data_loader.py` | Data sources |

## Quick Start
```bash
pip install -r requirements.txt
python train_model.py
streamlit run app.py
```
