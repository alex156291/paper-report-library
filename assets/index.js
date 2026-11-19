const form = document.querySelector("#filters");
const query = document.querySelector("#query");
const topic = document.querySelector("#topic");
const clear = document.querySelector("#clear");
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const reports = JSON.parse(document.querySelector("#report-index").textContent);

function element(tag, content, className) {
  const node = document.createElement(tag);
  if (content) node.textContent = content;
  if (className) node.className = className;
  return node;
}

function normalize(value) {
  return value.normalize("NFKC").toLowerCase().trim();
}

function dateLabel(date) {
  const [year, month, day] = date.split("-").map(Number);
  return year + " 年 " + month + " 月 " + day + " 日";
}

function reportRow(report) {
  const row = element("li", "", "report-row");
  const title = element("a", report.title, "report-title");
  title.href = report.page;
  title.lang = "en";
  const date = element("time", dateLabel(report.date), "row-date");
  date.dateTime = report.date;
  const tags = element("ul", "", "tag-list");
  tags.setAttribute("aria-label", "主題標籤");
  for (const tag of report.tags) tags.append(element("li", tag));
  row.append(title, date, tags);
  return row;
}

function render() {
  const terms = normalize(query.value).match(/[\p{L}\p{N}]+/gu) ?? [];
  const filtered = reports.filter((report) => {
    const searchable = normalize([report.title, report.subtitle, report.short, ...report.tags].join(" "));
    return (!topic.value || report.tags.includes(topic.value)) &&
      terms.every((term) => searchable.includes(term));
  });
  clear.disabled = !query.value && !topic.value;
  results.replaceChildren();
  status.textContent = filtered.length ? "共 " + filtered.length + " 篇報告" : "找不到符合條件的報告。";
  const weeks = new Map();
  for (const report of filtered) {
    if (!weeks.has(report.date)) weeks.set(report.date, []);
    weeks.get(report.date).push(report);
  }
  for (const [date, entries] of weeks) {
    const section = element("section", "", "week");
    const heading = element("h2");
    const time = element("time", dateLabel(date));
    time.dateTime = date;
    heading.append(time);
    const list = element("ul", "", "report-list");
    list.append(...entries.map(reportRow));
    section.append(heading, list);
    results.append(section);
  }
}

form.addEventListener("submit", (event) => event.preventDefault());
form.addEventListener("reset", (event) => {
  event.preventDefault();
  query.value = "";
  topic.value = "";
  render();
  query.focus();
});
query.addEventListener("input", render);
topic.addEventListener("change", render);

reports.sort((a, b) => b.date.localeCompare(a.date));
const tags = [...new Set(reports.flatMap((report) => report.tags))];
tags.sort((a, b) => a.localeCompare(b, "zh-Hant"));
for (const tag of tags) topic.add(new Option(tag, tag));
render();
