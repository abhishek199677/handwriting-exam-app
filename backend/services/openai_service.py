import os
from openai import AsyncOpenAI
from typing import List, Dict
import json

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))


class OpenAIService:

    async def analyze_handwriting_style(self, base64_images, student_name):
        messages = [
            {"role": "system", "content": """You are an expert handwriting analyst. Return ONLY valid JSON:
                {"letter_style":"print/cursive/mixed","slant":"right/left/upright","size":"small/medium/large",
                "pressure":"light/medium/heavy","ink_color":"blue/black","letter_irregularity":"low/medium/high",
                "baseline":"straight/slightly wavy/very wavy","style_description":"2-3 sentences",
                "char_height_estimate": 5}"""},
            {"role": "user", "content": [
                {"type": "text", "text": f"Analyze handwriting from '{student_name}' and return JSON:"},
                *base64_images
            ]}
        ]
        response = await client.chat.completions.create(
            model="gpt-4o", messages=messages, max_tokens=600,
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)

    async def ocr_label_characters(self, region_b64_list):
        """
        Use GPT-4 Vision to identify each cropped character region.
        Sends small batches of 5 images at a time for reliability.
        """
        labels = {}
        batch_size = 5  # small batches — reliable JSON responses

        for i in range(0, len(region_b64_list), batch_size):
            batch = region_b64_list[i:i + batch_size]
            region_ids = [r["region_id"] for r in batch]

            content = [
                {
                    "type": "text",
                    "text": (
                        "Look at each handwritten character image below. "
                        "For each one, identify the single character (letter a-z, A-Z, digit 0-9, or punctuation). "
                        "Return ONLY a JSON object like this example: "
                        "{\"region_0001\": \"a\", \"region_0002\": \"B\", \"region_0003\": \"3\"}\n"
                        "The region IDs for this batch are: " + ", ".join(region_ids)
                    )
                }
            ]

            for r in batch:
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{r['b64']}",
                        "detail": "low"   # low detail = faster + cheaper for tiny crops
                    }
                })

            try:
                response = await client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": content}],
                    max_tokens=200,
                    response_format={"type": "json_object"}
                )

                raw_content = response.choices[0].message.content

                # Guard against None or empty response
                if not raw_content or not raw_content.strip():
                    print(f"Batch {i}: empty response, skipping")
                    continue

                raw = json.loads(raw_content)

                # Sanitize: keep only single-char values
                clean = {
                    k: v.strip()[0]
                    for k, v in raw.items()
                    if isinstance(v, str) and len(v.strip()) >= 1
                }
                labels.update(clean)

            except json.JSONDecodeError as e:
                print(f"Batch {i}: JSON parse error — {e}, skipping")
            except Exception as e:
                print(f"Batch {i}: failed — {e}, skipping")

        print(f"OCR complete: labeled {len(labels)} characters")
        return labels

    async def style_answers(self, qa_pairs, style_profile, student_name):
        styled_pairs = []
        for qa in qa_pairs:
            prompt = f"""Rewrite this exam answer as a BCA 2nd year KLU student would naturally 
write by hand. Use abbreviations (eg., imp., def., w.r.t), keep it academically correct.
Question: {qa.get('question','')}
Answer: {qa.get('answer','')}
Return ONLY JSON: {{"styled_answer": "rewritten answer"}}"""
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1500,
                response_format={"type": "json_object"}
            )
            result = json.loads(response.choices[0].message.content)
            styled_pairs.append({
                "number": qa.get("number", ""),
                "question": qa.get("question", ""),
                "answer": result.get("styled_answer", qa.get("answer", ""))
            })
        return styled_pairs
