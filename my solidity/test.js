const { ethers } = require("ethers");

const provider = new ethers.JsonRpcProvider("HTTP://0.0.0.0:8545");

provider.getBlockNumber()
  .then(num => console.log("Connected! Latest block:", num))
  .catch(err => console.error("Connection failed:", err));
