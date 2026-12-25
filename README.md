# FloodPredictAI (Local ML Edition)

Weather-based urban flood risk assessment for Jakarta neighbourhoods. Hybrid design: a rule-based score and a locally trained machine-learning model (Random Forest, XGBoost or SVM, chosen by the user in the app; training data balanced with SMOTE oversampling) make the prediction, and an optional LLM (Google Gemini) explains the result and writes personalised advice from the rule-based plan.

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
- **AI analysis**: machine-learning prediction next to the rule-based score, explained in plain language by Gemini.
- **Personalised advice**: Gemini summarises the rule-based plan for the chosen location. Without an API key, or if Gemini fails, the app falls back to the rule-based text.

## Project structure

| File                                                          | Purpose                                                                                               |
| ------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `app.py`                                                      | Streamlit app and page layout                                                                         |
| `ui.py`                                                       | Visual theme (CSS, gradients, fonts) and HTML components                                              |
| `mitigation.py`                                               | Rule-based mitigation, response and activity planner                                                  |
| `llm.py`                                                      | Gemini explanations and personalised advice, with fallback and safety check                           |
| `scoring.py`                                                  | Weighted rule-based risk score                                                                        |
| `local_analyzer.py`                                           | Machine-learning prediction and analysis                                                              |
| `train_model.py`                                              | Builds the training data, balances it with SMOTE, trains and evaluates Random Forest, XGBoost and SVM |
| `models/flood_model_<model>.pkl`                              | One trained file per model, loaded by the app                                                         |
| `models/model_comparison.json`                                | Test results of all models, shown in the app's comparison table                                       |
| `weather.py`, `elevation.py`, `overpass.py`, `data_loader.py` | Data sources                                                                                          |

## Gemini API key (optional)

Streamlit Cloud: **Settings > Secrets**

```toml
GEMINI_API_KEY = "your-key"
```

Local: put `GEMINI_API_KEY=your-key` in a `.env` file. Never commit the key.

## Quick Start

```bash
pip install -r requirements.txt
python train_model.py              # trains all three models
# python train_model.py svm        # or only one of them
streamlit run app.py
```
