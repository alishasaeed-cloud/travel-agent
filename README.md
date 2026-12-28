# 🔭 AI Research Agent

A single CrewAI agent that searches the web (DuckDuckGo, free) and writes a sourced report with Google Gemini.

## File structure

```
ai-research-agent/
├── app.py                 # the web page (Streamlit)
├── research_agent.py      # the agent and model fallback
├── search_tool.py         # free web search
├── requirements.txt       # libraries
├── README.md
├── .gitignore
└── .streamlit/
    ├── config.toml        # colours
    └── secrets.toml.example
```

## 1. Get a free Gemini key
Open https://aistudio.google.com/apikey, sign in, click **Create API key**, copy it.
Never put this key in your code or on GitHub.

## 2. Run on your computer (optional)
Install Python 3.12, open a terminal in this folder:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Mac / Linux
pip install -r requirements.txt
```

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, paste your key, then:

```
streamlit run app.py
```

## 3. Upload to GitHub
1. On github.com click **+ → New repository**, name it `ai-research-agent`, click **Create**.
2. Click **uploading an existing file**.
3. Unzip the project, open the folder, drag **everything inside it** into the page.
4. Click **Commit changes**.
5. Check that `.streamlit/config.toml` is listed. If your computer hid that folder:
   **Add file → Create new file**, type `.streamlit/config.toml` as the name, paste the contents.

## 4. Deploy on Streamlit Community Cloud
1. Go to https://share.streamlit.io and sign in with GitHub.
2. **Create app → Deploy from GitHub**. Choose your repository, branch `main`, file `app.py`.
3. Open **Advanced settings**: choose **Python 3.12**, and in **Secrets** paste:
   `GEMINI_API_KEY = "your-real-key"`
4. Click **Deploy**. The first build takes a few minutes.

## Models and free limits
The app tries `gemini-helium` first and moves down the list in `research_agent.py`
when a model is limited, busy or unavailable. Limits are per Google project, not per
visitor, so everyone using your app shares them. Making extra keys in the same project
does not add quota. See your limits in Google AI Studio. On the free tier Google may use
prompts to improve its products, so do not research private information.

## Common problems
| Problem | Fix |
|---|---|
| "No API key found" | App → Settings → Secrets, add the key, save |
| "Google rejected the API key" | Create a new key and replace it |
| Build fails | Delete the app and redeploy with Python 3.12 |
| Search returns nothing | Wait a minute and retry |
| "Free limit is used up" | Wait, or paste another person's own key in the sidebar |
