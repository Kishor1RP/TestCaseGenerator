import google.generativeai as genai

# Paste your API key here
genai.configure(api_key="AIzaSyDh_xwUncXoN1gwUWL2aSUVAn0XzpwWgq0")

print("List of available models:")
for m in genai.list_models():
    if 'generateContent' in m.supported_generation_methods:
        print(m.name)