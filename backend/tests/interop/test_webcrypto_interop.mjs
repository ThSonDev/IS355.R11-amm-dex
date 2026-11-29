import assert from "node:assert/strict";
import fs from "node:fs";
const { envelope, k_base64, auditor_private_pkcs8_pem, expected_receipt } = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const b64 = s => Uint8Array.from(Buffer.from(s, "base64"));
const der = p => b64(p.replace(/-----(BEGIN|END) PRIVATE KEY-----/g, "").replace(/\s+/g, ""));

const rawK = b64(k_base64);
const aesKey = await globalThis.crypto.subtle.importKey("raw", rawK, { name: "AES-GCM" }, false, ["decrypt"]);
const pt1 = await globalThis.crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(envelope.iv), tagLength: 128 }, aesKey, b64(envelope.ciphertext));
assert.deepEqual(JSON.parse(new TextDecoder().decode(pt1)), expected_receipt);

const rsaKey = await globalThis.crypto.subtle.importKey("pkcs8", der(auditor_private_pkcs8_pem), { name: "RSA-OAEP", hash: "SHA-256" }, false, ["decrypt"]);
const unwrappedK = await globalThis.crypto.subtle.decrypt({ name: "RSA-OAEP" }, rsaKey, b64(envelope.wrapAuditor));
assert.deepEqual(new Uint8Array(unwrappedK), rawK);

const aesKey2 = await globalThis.crypto.subtle.importKey("raw", unwrappedK, { name: "AES-GCM" }, false, ["decrypt"]);
const pt2 = await globalThis.crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(envelope.iv), tagLength: 128 }, aesKey2, b64(envelope.ciphertext));
assert.deepEqual(JSON.parse(new TextDecoder().decode(pt2)), expected_receipt);
console.log("[PASS] Web Crypto interop verified");
