import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";

const SOURCE_BASE = "https://raw.githubusercontent.com/MiladJoodi/FarsiUI/main/calendar";
const OUTPUT_DIR = "calendar";

function currentJalaliYear() {
  const value = new Intl.DateTimeFormat("en-US-u-ca-persian", {
    timeZone: "Asia/Tehran",
    year: "numeric",
  }).format(new Date());
  const year = Number(value.replace(/[^0-9]/g, ""));
  if (!Number.isInteger(year) || year < 1300 || year > 1600) {
    throw new Error(`Could not determine Jalali year: ${value}`);
  }
  return year;
}

async function getJson(url) {
  const response = await fetch(url, {
    headers: { accept: "application/json" },
    signal: AbortSignal.timeout(15000),
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}: ${url}`);
  return response.json();
}

function sha256(text) {
  return createHash("sha256").update(text, "utf8").digest("hex");
}

const requestedYear = process.argv.find((arg) => arg.startsWith("--year="))?.split("=")[1];
const year = requestedYear ? Number(requestedYear) : currentJalaliYear();
if (!Number.isInteger(year) || year < 1300 || year > 1600) {
  throw new Error(`Invalid Jalali year: ${requestedYear}`);
}

const meta = await getJson(`${SOURCE_BASE}/meta.json`);
if (meta.schemaVersion !== 1 || !Array.isArray(meta.years) || !meta.years.includes(year)) {
  throw new Error(`Upstream has not published a supported calendar for ${year}`);
}
if (meta.license?.data !== "CC0-1.0" ||
    !String(meta.source ?? "").includes("University of Tehran Calendar Center")) {
  throw new Error("Upstream provenance or data license validation failed");
}

const sourcePath = `years/${year}/holidays.json`;
const source = await getJson(`${SOURCE_BASE}/${sourcePath}`);
if (source.schemaVersion !== 1 || source.year !== year ||
    !Array.isArray(source.items) || source.items.length === 0 ||
    !String(source.source ?? "").includes("calendar.ut.ac.ir")) {
  throw new Error("Upstream holiday JSON structure or provenance is invalid");
}

const rawDates = source.items
  .filter((item) => item?.isHoliday === true)
  .map((item) => item.date);

if (rawDates.length === 0) throw new Error("No official holidays found");
const datePattern = new RegExp(`^${year}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`);
for (const date of rawDates) {
  if (typeof date !== "string" || !datePattern.test(date)) {
    throw new Error(`Invalid holiday date in upstream JSON: ${date}`);
  }
}

const dates = [...new Set(rawDates)].sort().map((date) => date.replaceAll("-", "/"));
if (dates.length < 10 || dates.length > 100) {
  throw new Error(`Unexpected number of distinct holidays: ${dates.length}`);
}

const output = {
  schemaVersion: 1,
  year,
  source: "FarsiUI calendar JSON; upstream source: Official University of Tehran Calendar Center; CC0-1.0",
  sourceRepository: "https://github.com/MiladJoodi/FarsiUI",
  sourceFile: `calendar/${sourcePath}`,
  sourceDataVersion: source.dataVersion ?? meta.dataVersion ?? "unknown",
  holidays: dates,
};
const yearText = JSON.stringify(output, null, 2) + "\n";
const yearHash = sha256(yearText);

await mkdir(OUTPUT_DIR, { recursive: true });
const yearFile = `${OUTPUT_DIR}/${year}.json`;
await writeFile(yearFile, yearText, "utf8");

let previous = { years: [] };
try {
  previous = JSON.parse(await readFile(`${OUTPUT_DIR}/manifest.json`, "utf8"));
} catch {}
const entries = new Map((previous.years ?? []).map((item) => [item.year, item]));
entries.set(year, { year, file: `${year}.json`, sha256: yearHash });
const years = [...entries.values()].sort((a, b) => a.year - b.year);
const version = years.map((item) => {
  if (item.year === year) return `${year}.${output.sourceDataVersion}`;
  return `${item.year}.retained`;
}).join("+");
const manifest = {
  schemaVersion: 1,
  version,
  updatedAt: new Date().toISOString(),
  years,
};
await writeFile(`${OUTPUT_DIR}/manifest.json`, JSON.stringify(manifest, null, 2) + "\n", "utf8");

console.log(`Published candidate: ${year}; ${dates.length} distinct holidays; SHA-256 ${yearHash}`);
