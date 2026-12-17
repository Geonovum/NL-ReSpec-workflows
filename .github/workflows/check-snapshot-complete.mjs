// Controleert of ReSpec het document volledig heeft opgebouwd.
// Kan ReSpec gedeelde teksten of instellingen niet ophalen, bijvoorbeeld omdat de
// server niet bereikbaar is, dan schrijft het de snapshot toch weg zonder fout.
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";

const snapshotPath = process.argv[2] ?? "snapshot.html";
const html = readFileSync(snapshotPath, "utf8")
  .replace(/<!--[\s\S]*?-->/g, "")
  .replace(/<(script|style)\b[\s\S]*?<\/\1\s*>/gi, "");

// Na het invoegen verwijdert ReSpec het data-include-attribuut. Staat het er
// nog, dan is die tekst niet ingevoegd.
const includes = new Set();
let hasHeader = false;
for (const [tag] of html.matchAll(/<[a-z][^\s>]*(?:"[^"]*"|'[^']*'|[^'">])*>/gi)) {
  const include = tag.match(/\sdata-include=(?:"([^"]*)"|'([^']*)')/i);
  if (include && !isEmptyFile(include[1] ?? include[2])) includes.add(include[1] ?? include[2]);
  if (/\sclass=["'](?:[^"']*\s)?head(?:\s[^"']*)?["']/i.test(tag)) hasHeader = true;
}

// Een leeg bestand in de repository laat ReSpec ook staan, maar daar ontbreekt niets.
function isEmptyFile(source) {
  const file = path.join(path.dirname(snapshotPath), source);
  return !/^[a-z]+:/i.test(source) && existsSync(file) && readFileSync(file, "utf8").trim() === "";
}

const problems = [...includes].map((source) => `Niet ingevoegde tekst: ${source}`);
if (!hasHeader) {
  problems.push("De kop van het document (titel, status en versies) ontbreekt.");
}

if (problems.length > 0) {
  for (const problem of problems) {
    console.log(`::error title=Snapshot onvolledig::${problem}`);
  }
  console.log("ReSpec heeft het document niet volledig opgebouwd. Draai de workflow opnieuw; controleer bij herhaling of de genoemde bestanden bereikbaar zijn.");
  process.exit(1);
}

console.log("Snapshot volledig: alle teksten zijn ingevoegd en de kop is aanwezig.");
