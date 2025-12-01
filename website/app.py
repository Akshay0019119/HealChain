from flask import Flask, render_template, request, jsonify
from web3 import Web3
import json
from dotenv import load_dotenv
import os
from pymongo import MongoClient
from flask_cors import CORS
import joblib
import numpy as np
import warnings

# Ignore sklearn version warnings safely
warnings.filterwarnings("ignore", category=UserWarning)

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests if needed
app.secret_key = os.getenv('SECRET_KEY', 'EHR_WEBSITE_SECRET')

# ------------------- Web3 Setup -------------------
ganache_url = os.getenv("PROVIDER_URL", "http://127.0.0.1:7545")
w3 = Web3(Web3.HTTPProvider(ganache_url))
if not w3.is_connected():
    raise ConnectionError("Web3 is not connected. Make sure Ganache is running.")

# Load contract ABI
abi_file = "contract_abi.json"
try:
    with open(abi_file, "r") as f:
        contract_abi = json.load(f)
except FileNotFoundError:
    raise FileNotFoundError(f"{abi_file} not found in the website folder")

# Contract address from .env
contract_address = os.getenv("CONTRACT_ADDRESS")
if not contract_address:
    raise ValueError("CONTRACT_ADDRESS not found in .env file")
contract = w3.eth.contract(address=Web3.to_checksum_address(contract_address), abi=contract_abi)

# ------------------- MongoDB Setup -------------------
mongo_uri = os.getenv("MONGO_URI")
if not mongo_uri:
    raise ValueError("MONGO_URI not found in .env file")
client = MongoClient(mongo_uri)
db = client.ehr_database
records_collection = db.records

# ------------------- Machine Learning Setup -------------------
try:
    model = joblib.load("diabetes_model.pkl")
    scaler = joblib.load("scaler.pkl")
    print("✅ Diabetes model loaded successfully")
except Exception as e:
    model = None
    print(f"⚠️ Failed to load diabetes model: {e}")

# ------------------- Utility -------------------
def get_account(private_key):
    try:
        # Accept private_key with or without 0x prefix
        if private_key and not private_key.startswith("0x"):
            private_key = "0x" + private_key
        return w3.eth.account.from_key(private_key)
    except Exception as e:
        print(f"Error getting account: {e}")
        return None

# ------------------- Routes -------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/add_record")
def add_record_page():
    return render_template("add_record.html")

@app.route("/view_record")
def view_record_page():
    return render_template("view_record.html")

@app.route("/authorize")
def authorize_page():
    return render_template("authorize.html")

@app.route("/revoke")
def revoke_page():
    return render_template("revoke_provider.html")

# ------------------- Smart Contract Interactions -------------------
@app.route("/add_record_submit", methods=["POST"])
def add_record_submit():
    data = request.get_json()
    account = get_account(data.get("privateKey"))
    if not account:
        return jsonify({"error": "Invalid private key."}), 400

    try:
        chain_id = w3.eth.chain_id
        nonce = w3.eth.get_transaction_count(account.address)

        tx = contract.functions.addRecord(data["record"]).build_transaction({
            'chainId': chain_id,
            'gas': 200000,
            'gasPrice': w3.eth.gas_price,
            'nonce': nonce,
        })
        signed_tx = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)

        # Save record in MongoDB
        records_collection.insert_one({
            "tx_hash": tx_hash.hex(),
            "patient_address": account.address,
            "record_data": data["record"],
            "timestamp": w3.eth.get_block('latest').timestamp
        })

        return jsonify({"tx_hash": tx_hash.hex()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/get_record_submit", methods=["POST"])
def get_record_submit():
    data = request.get_json()
    try:
        # call() can accept a tx dict; providerAddress here is the caller
        record, timestamp = contract.functions.getRecord(
            data["patientAddress"], int(data["recordIndex"])
        ).call({'from': data['providerAddress']})

        mongo_record = records_collection.find_one({
            "patient_address": data["patientAddress"],
            "record_data": record,
            "timestamp": timestamp
        })

        if mongo_record:
            return jsonify({"record": record, "timestamp": timestamp})
        else:
            return jsonify({"error": "Record not found in MongoDB."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/authorize_provider_submit", methods=["POST"])
def authorize_provider_submit():
    data = request.get_json()
    account = get_account(data.get("privateKey"))
    if not account:
        return jsonify({"error": "Invalid private key."}), 400
    try:
        chain_id = w3.eth.chain_id
        nonce = w3.eth.get_transaction_count(account.address)

        tx = contract.functions.authorizeProvider(data["providerAddress"]).build_transaction({
            'chainId': chain_id,
            'gas': 200000,
            'gasPrice': w3.eth.gas_price,
            'nonce': nonce,
        })
        signed_tx = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        return jsonify({"tx_hash": tx_hash.hex()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/revoke_provider_submit", methods=["POST"])
def revoke_provider_submit():
    data = request.get_json()
    account = get_account(data.get("privateKey"))
    if not account:
        return jsonify({"error": "Invalid private key."}), 400
    try:
        chain_id = w3.eth.chain_id
        nonce = w3.eth.get_transaction_count(account.address)

        tx = contract.functions.revokeProvider(data["providerAddress"]).build_transaction({
            'chainId': chain_id,
            'gas': 200000,
            'gasPrice': w3.eth.gas_price,
            'nonce': nonce,
        })
        signed_tx = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)

        return jsonify({"tx_hash": tx_hash.hex()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ------------------- Misc Utilities ------------------- 
@app.route("/test_transaction", methods=["POST"])
def test_transaction():
    data = request.get_json()
    account = get_account(data.get("privateKey"))
    if not account:
        return jsonify({"error": "Invalid private key."}), 400
    try:
        chain_id = w3.eth.chain_id
        nonce = w3.eth.get_transaction_count(account.address)
        tx = {
            'to': '0x0000000000000000000000000000000000000000',
            'gas': 21000,
            'gasPrice': w3.eth.gas_price,
            'nonce': nonce,
            'value': 0,
            'chainId': chain_id
        }
        signed_tx = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        return jsonify({"tx_hash": tx_hash.hex()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/mine_block_test")
def mine_block_test():
    try:
        w3.provider.make_request("evm_mine", [])
        new_block = w3.eth.get_block('latest')
        return jsonify({"success": True, "block_number": new_block['number'], "block_hash": new_block['hash'].hex()})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/mine_block_page")
def mine_block_page():
    return render_template("mine_block.html")

@app.route("/test_transaction_page")
def test_transaction_page():
    return render_template("test_transaction.html")

@app.route("/test_web3")
def test_web3_route():
    return "Web3 connection is working!"

# ------------------- Diabetes Prediction (Interactive) -------------------
@app.route("/predict_diabetes", methods=["POST"])
def predict_diabetes():
    data = request.get_json()
    if not model:
        return jsonify({"error": "Model not loaded."}), 500
    try:
        features = np.array([[
            data['Pregnancies'], data['Glucose'], data['BloodPressure'],
            data['SkinThickness'], data['Insulin'], data['BMI'],
            data['DiabetesPedigreeFunction'], data['Age']
        ]])
        features_scaled = scaler.transform(features)
        prediction = model.predict(features_scaled)[0]
        probability = model.predict_proba(features_scaled)[0][prediction]
        confidence = round(float(probability) * 100, 2)
        result = "Diabetic" if prediction == 1 else "Not Diabetic"

        # Log prediction in MongoDB with confidence
        db.predictions.insert_one({
            "inputs": data,
            "result": result,
            "confidence": confidence
        })

        # Return both result and confidence for dynamic UI
        return jsonify({
            "result": result,
            "confidence": confidence
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ------------------- Run Flask -------------------
if __name__ == '__main__':
    app.run(debug=True)
