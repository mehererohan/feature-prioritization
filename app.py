import streamlit as st
import os
import json
import pandas as pd
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

st.title("Feature Prioritizer")
st.caption("Powered by Flowdesk — enter your feature ideas and we'll rank them for you.")

features = st.text_area("Enter feature ideas — one per line", height=200, placeholder="e.g.\nDark mode\nSlack integration\nMobile app\nAI task suggestions")

if st.button("Prioritize"):
    if not features.strip():
        st.warning("Please enter at least one feature.")
    else:
        feature_list = [f.strip() for f in features.strip().splitlines() if f.strip()]

        with st.spinner("Analyzing features..."):
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "user",
                        "content": f"""You are a product management expert. Analyze these feature ideas for a project management tool and score each one.

Reply ONLY with a JSON array, no explanation, no markdown.

For each feature return:
{{
  "feature": "feature name",
  "impact": <1-10 integer>,
  "effort": <1-10 integer>,
  "reason": "one sentence explaining the score"
}}

Features to analyze:
{chr(10).join(f"- {f}" for f in feature_list)}

Return a JSON array of these objects. JSON only."""
                    }
                ]
            )

            raw = response.choices[0].message.content
            clean = raw.replace("```json", "").replace("```", "").strip()

            try:
                data = json.loads(clean)
                st.session_state.features_data = data
            except json.JSONDecodeError:
                st.error("Something went wrong parsing the AI response.")

if "features_data" in st.session_state:
    st.markdown("### Adjust scores")
    st.caption("The AI gave these initial scores — override them based on your context.")

    updated = []
    for item in st.session_state.features_data:
        with st.expander(f"{item['feature']}"):
            st.caption(item["reason"])
            col1, col2 = st.columns(2)
            impact = col1.slider("Impact", 1, 10, item["impact"], key=f"impact_{item['feature']}")
            effort = col2.slider("Effort", 1, 10, item["effort"], key=f"effort_{item['feature']}")
            updated.append({
                "Feature": item["feature"],
                "Impact": impact,
                "Effort": effort,
                "Priority Score": round(impact / effort, 1),
                "Reason": item["reason"]
            })

    df = pd.DataFrame(updated).sort_values("Priority Score", ascending=False).reset_index(drop=True)
    df.index = df.index + 1

    st.markdown("### Prioritized table")

    def color_score(val):
        if val >= 2:
            return "background-color: #EAF3DE; color: #27500A"
        elif val >= 1:
            return "background-color: #FAEEDA; color: #633806"
        else:
            return "background-color: #FCEBEB; color: #791F1F"

    st.dataframe(
    df.style.applymap(color_score, subset=["Priority Score"]).format({"Priority Score": "{:.1f}"}),
    use_container_width=True,
    column_config={
        "Reason": st.column_config.TextColumn(width="large"),
        "Feature": st.column_config.TextColumn(width="medium"),
    }
)
    