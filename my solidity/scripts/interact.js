// scripts/interact.js

const hre = require("hardhat");
const path = require("path");
const fs = require("fs");

async function main() {
  const [deployer] = await hre.ethers.getSigners();

  console.log("Connected as:", deployer.address);

  // Contract address after deployment
  const contractAddress = "0x5FbDB2315678afecb367f032d93F642f64180aa3";

  // Get ABI from build artifacts
  const artifactPath = path.join(__dirname, "../artifacts/contracts/EHR.sol/EHR.json");
  const contractABI = JSON.parse(fs.readFileSync(artifactPath)).abi;

  // Create contract instance
  const contract = new hre.ethers.Contract(contractAddress, contractABI, deployer);

  // Define which patient's record to fetch (deployer for now)
  const patientAddress = deployer.address;
  const recordIndex = 0;

  try {
  const [data, timestamp] = await contract.getRecord(patientAddress, recordIndex);
  console.log(`✅ Record #${recordIndex} for ${patientAddress}:`);
  console.log(`Data: ${data}`);
  console.log(`Timestamp: ${new Date(Number(timestamp) * 1000).toLocaleString()}`);
} catch (error) {
  console.error("❌ Error fetching record:", error.message);
}

}

main().catch((error) => {
  console.error("Script failed:", error.message);
  process.exitCode = 1;
});
