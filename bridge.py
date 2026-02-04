from flask import Flask, request, jsonify
import os
import json
import random
import asyncio
from dotenv import load_dotenv
from livekit import api

load_dotenv(".env")

app = Flask(__name__)


async def dispatch_call(phone, name , date):

    url = os.getenv("LIVEKIT_URL")
    api_key = os.getenv("LIVEKIT_API_KEY")
    api_secret = os.getenv("LIVEKIT_API_SECRET")

    lk_api = api.LiveKitAPI(
        url=url,
        api_key=api_key,
        api_secret=api_secret,
    )

    # Validate
    phone = str(phone).strip()

    if not phone:
        return {"status": "error", "msg": "phone missing"}

    if not phone.startswith("+"):
        phone = "+91" + phone

    room_name = f"call-{phone.replace('+','')}-{random.randint(1000,9999)}"

    print(f"🚀 Dispatching call → {phone}")
    print(f"👤 Name → {name}")
    print(f"📌 Room → {room_name}")

    req = api.CreateAgentDispatchRequest(
        agent_name="myfirstproject",
        room=room_name,

        metadata=json.dumps({
            "phone_number": phone,
            "customer_name": name,
            "date": date
        })
    )

    await lk_api.agent_dispatch.create_dispatch(req)
    await lk_api.aclose()

    return {"status": "ok"}



@app.route('/call', methods=['POST'])
def call():
    phone = request.form.get('phone')
    name  = request.form.get('name')
    date  = request.form.get('date')
    
 
    if not phone or not name or not date:
        return jsonify({
            "status": "error",
            "msg": "phone, name and date are required"
        }), 400

    try:
        asyncio.run(dispatch_call(phone, name, date))
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500



if __name__ == '__main__':
    app.run(port=5005, host="0.0.0.0")
