/**
 * Reads mongo_insert.js (Mongo shell), captures insertMany payloads, writes db_script.sql.
 * Run: node mongo_to_postgres.js
 */
const fs = require("fs");
const path = require("path");

global.ObjectId = function ObjectId(hex) {
  return String(hex);
};

const batches = [];
const db = {
  getCollection(name) {
    return {
      deleteMany() {},
      insertMany(docs) {
        batches.push({ name, docs: Array.isArray(docs) ? docs : [] });
      },
    };
  },
};

const root = __dirname;
const mongoPath = path.join(root, "mongo_insert.js");
const code = fs.readFileSync(mongoPath, "utf8");

try {
  eval(code);
} catch (e) {
  console.error("Eval failed:", e.message);
  process.exit(1);
}

function escSqlStr(s) {
  return "'" + String(s).replace(/'/g, "''") + "'";
}

function jsonToJsonbLiteral(obj) {
  const j = JSON.stringify(obj);
  return "'" + j.replace(/'/g, "''") + "'::jsonb";
}

function toBool(v, fallback = false) {
  if (typeof v === "boolean") return v;
  if (v === null || v === undefined) return fallback;
  const s = String(v).trim().toLowerCase();
  if (["1", "true", "yes", "on"].includes(s)) return true;
  if (["0", "false", "no", "off"].includes(s)) return false;
  return fallback;
}

function boolSql(v) {
  return v ? "TRUE" : "FALSE";
}

function intSql(v) {
  if (v === null || v === undefined || v === "") return "NULL";
  const n = Number(v);
  if (!Number.isFinite(n)) return "NULL";
  return String(Math.trunc(n));
}

function quoteIdent(name) {
  return '"' + String(name).replace(/"/g, '""') + '"';
}

const lines = [];
lines.push("-- PostgreSQL script generated from mongo_insert.js");
lines.push("-- Schema: pte | One table per MongoDB collection; document body in JSONB.");
lines.push("-- Regenerate after mongo_insert.js changes: node mongo_to_postgres.js");
lines.push("");
lines.push("CREATE SCHEMA IF NOT EXISTS pte;");
lines.push("SET search_path TO pte;");
lines.push("");
lines.push("BEGIN;");
lines.push("");

for (const { name, docs } of batches) {
  const ident = quoteIdent(name);
  lines.push(`DROP TABLE IF EXISTS ${ident} CASCADE;`);
  lines.push(`CREATE TABLE ${ident} (`);
  lines.push("  id TEXT PRIMARY KEY,");
  lines.push('  "index" INTEGER,');
  lines.push('  "isAI" BOOLEAN NOT NULL DEFAULT FALSE,');
  lines.push('  "isExam" BOOLEAN NOT NULL DEFAULT FALSE,');
  lines.push('  "isFree" BOOLEAN NOT NULL DEFAULT FALSE,');
  lines.push('  "isPresentation" BOOLEAN NOT NULL DEFAULT FALSE,');
  lines.push("  doc JSONB NOT NULL");
  lines.push(");");
  lines.push("");
  for (const doc of docs) {
    const mid = doc && doc._id;
    if (mid == null) {
      console.warn("Skipping row without _id in collection", name);
      continue;
    }
    const payload = { ...doc };
    const rowIndex = payload.id;
    const isAI = toBool(payload.isAI, false);
    const isExam = toBool(payload.isExam, false);
    const isFree = toBool(payload.isFree, false);
    delete payload.id;
    delete payload.isAI;
    delete payload.isExam;
    delete payload.isFree;
    lines.push(
      `INSERT INTO ${ident} (id, "index", "isAI", "isExam", "isFree", "isPresentation", doc) VALUES (${escSqlStr(mid)}, ${intSql(rowIndex)}, ${boolSql(isAI)}, ${boolSql(isExam)}, ${boolSql(isFree)}, FALSE, ${jsonToJsonbLiteral(payload)});`
    );
  }
  lines.push("");
}

lines.push("COMMIT;");
lines.push("");

const outPath = path.join(root, "db_script.sql");
fs.writeFileSync(outPath, lines.join("\n"), "utf8");
console.log("Wrote", outPath);
console.log("Tables:", batches.length, "Total rows:", batches.reduce((n, b) => n + b.docs.length, 0));
