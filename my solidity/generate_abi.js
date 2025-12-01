const fs = require("fs");
const hre = require("hardhat");

async function main() {
    // Get contract factory
    const Contract = await hre.ethers.getContractFactory("EHR");

    // Get ABI as JSON string
    const abi = JSON.stringify(Contract.interface.format("json"));

    // Write ABI to website folder
    fs.writeFileSync("../website/contract_abi.json", abi);

    console.log("ABI written to website/contract_abi.json");
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
