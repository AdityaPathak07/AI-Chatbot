from db.collections.files import files_collection
from bson import ObjectId
from pdf2image import convert_from_path
import os
import base64
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


async def process_file(id: str, file_path: str):
    await files_collection.update_one(
        {"_id": ObjectId(id)}, {"$set": {"status": "processing"}}
    )
    await files_collection.update_one(
        {"_id": ObjectId(id)}, {"$set": {"status": "converting to images"}}
    )

    # Step 1: Convert PDF to images (all pages)
    pages = convert_from_path(file_path)
    images = []

    for i, page in enumerate(pages):
        image_save_path = f"/mnt/uploads/images/{id}/image-{i}.jpg"
        os.makedirs(os.path.dirname(image_save_path), exist_ok=True)
        page.save(image_save_path, "JPEG")
        images.append(image_save_path)

    await files_collection.update_one(
        {"_id": ObjectId(id)}, {"$set": {"status": "converting to images successful"}}
    )

    # Step 2: Build content with ALL pages
    content = [
        {
            "type": "input_text",
            "text": "Based on the resume below (all pages), roast this resume",
        }
    ]

    for img_path in images:
        content.append(
            {
                "type": "input_image",
                "image_url": f"data:image/jpeg;base64,{encode_image(img_path)}",
            }
        )

    result = client.responses.create(
        model="gpt-4.1",
        input=[{"role": "user", "content": content}],
    )

    await files_collection.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": "processed", "result": result.output_text}},
    )