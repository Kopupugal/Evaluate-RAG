import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
c = OpenAI(base_url=os.environ["JUDGE_BASE_URL"], api_key=os.environ["JUDGE_API_KEY"])
r = c.chat.completions.create(
    model=os.environ["JUDGE_MODEL_SMALL"],
    messages=[{"role": "user", "content": "Say hi"}],
)
print(r.choices[0].message.content)