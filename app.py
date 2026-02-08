import os
import io
import pandas as pd
from flask import Flask, render_template, request, send_file
from huggingface_hub import InferenceClient
from datetime import datetime

app = Flask(__name__)

# --- CONFIGURATION ---
HF_TOKEN = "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" 
client = InferenceClient(api_key=HF_TOKEN)

if not os.path.exists('downloads'):
    os.makedirs('downloads')

@app.route('/')
def index():
    return render_template('index.html', result=None)

@app.route('/generate', methods=['POST'])
def generate_tests():
    user_story = request.form.get('user_story')

    messages = [
        {
            "role": "user", 
            "content": f"""
            Act as a Senior QA Automation Engineer.
            User Story: "{user_story}"
            
            Task: Generate a robust Test Suite.
            
            RULES:
            1. Generate between 10 and 15 unique test cases.
            2. You MUST cover: Positive, Negative, Edge Cases, Security.
            3. Columns: TestType, TestCaseID, Scenario, Steps, ExpectedResult
            4. Output ONLY raw CSV data. Do not use markdown.
            """
        }
    ]

    try:
        # Llama-3 is working great, we keep it!
        response = client.chat_completion(
            model="meta-llama/Meta-Llama-3-8B-Instruct", 
            messages=messages,
            max_tokens=2000, 
            temperature=0.5
        )
        generated_text = response.choices[0].message.content.strip()

    except Exception as e:
        return render_template('index.html', error=f"AI Error: {e}")

    # --- THE FIX: ROBUST PARSING ---
    try:
        # 1. Clean up markdown formatting if present
        clean_text = generated_text.replace("```csv", "").replace("```", "").strip()
        
        # 2. Find the actual start of the CSV (Skip "Here is your CSV..." intros)
        lines = clean_text.split('\n')
        csv_start_index = 0
        
        # We look for the line that contains our expected headers
        for i, line in enumerate(lines):
            if "TestCaseID" in line and "Scenario" in line:
                csv_start_index = i
                break
        
        # Rejoin only the valid CSV lines
        final_csv_string = "\n".join(lines[csv_start_index:])

        # 3. Create DataFrame
        csv_io = io.StringIO(final_csv_string)
        df = pd.read_csv(csv_io, on_bad_lines='skip')
        
        # 4. Smart Sorting
        # Ensure 'TestType' column exists (normalize it if AI named it slightly differently)
        df.columns = df.columns.str.strip() # Remove spaces from headers
        
        if 'TestType' in df.columns:
            custom_order = ["Positive", "Negative", "Edge Case", "Security"]
            df['TestType'] = pd.Categorical(df['TestType'], categories=custom_order, ordered=True)
            df = df.sort_values('TestType')
        
        # Save File
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"TestCases_{timestamp}.csv"
        filepath = os.path.join('downloads', filename)
        df.to_csv(filepath, index=False)
        
        table_html = df.to_html(classes='table table-striped table-hover table-bordered', index=False)

    except Exception as e:
        # Show the raw output in the error message so we can debug if needed
        return render_template('index.html', error=f"Parsing Error: {e} <br>Raw AI Output: <pre>{generated_text}</pre>")

    return render_template('index.html', result=table_html, filename=filename)

@app.route('/download/<filename>')
def download_file(filename):
    filepath = os.path.join('downloads', filename)
    return send_file(filepath, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)