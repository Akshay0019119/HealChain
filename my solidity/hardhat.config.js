require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

const { PRIVATE_KEY, PROVIDER_URL } = process.env;

console.log("Using Ganache with Provider:", PROVIDER_URL);
console.log("Loaded Private Key:", PRIVATE_KEY ? PRIVATE_KEY.slice(0, 10) + "..." : "MISSING!");

module.exports = {
  solidity: "0.8.28",
  networks: {
    ganache: {
      url: PROVIDER_URL || "HTTP://0.0.0.0:8545", // fallback if .env missing
      accounts: PRIVATE_KEY ? [PRIVATE_KEY] : [],
    },
  },
};
