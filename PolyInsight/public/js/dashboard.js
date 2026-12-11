const uploadErrors = {
  missing: "Choose a CSV file to upload.",
  size: "The CSV exceeds the 5 MB limit.",
  format: "Choose a non-empty file with a .csv extension.",
  storage: "The file could not be saved. Try again."
};

const uploadError = new URLSearchParams(location.search).get("upload");
if (Object.hasOwn(uploadErrors, uploadError)) {
  const notice = document.querySelector("#upload-error");
  notice.textContent = uploadErrors[uploadError];
  notice.hidden = false;
}

const dataset = document.querySelector("#dataset");

if (dataset.dataset.content) {
  const { headers, preview, columns, stats, charts } = JSON.parse(dataset.dataset.content);
  const numberFormat = new Intl.NumberFormat("en");
  document.querySelectorAll(".summary dd").forEach((value) => {
    value.textContent = numberFormat.format(Number(value.textContent));
  });

  const addRow = (section, values, tag) => {
    const row = section.insertRow();
    for (const value of values) {
      const cell = document.createElement(tag);
      if (tag === "th") cell.scope = "col";
      cell.textContent = value;
      row.append(cell);
    }
  };

  const head = document.querySelector("#table-head");
  const body = document.querySelector("#table-body");
  addRow(head, headers, "th");
  preview.forEach((row) => addRow(body, row, "td"));
  document.querySelector("#preview-count").textContent = preview.length
    ? `First ${preview.length} ${preview.length === 1 ? "row" : "rows"}`
    : "No data rows";

  if (stats) {
    const select = document.querySelector("#metric");
    for (const column of columns) {
      select.add(new Option(column.label, column.index));
    }
    select.value = String(stats.index);
    select.addEventListener("change", () => {
      location.assign(`/dashboard/${encodeURIComponent(dataset.dataset.id)}/${select.value}`);
    });

    const trend = document.querySelector("#trend");
    trend.src = `data:image/svg+xml;base64,${charts[0]}`;
    trend.alt = `${stats.label} in CSV row order, from a minimum of ${stats.min} to a maximum of ${stats.max}.`;
    const distribution = document.querySelector("#distribution");
    distribution.src = `data:image/svg+xml;base64,${charts[1]}`;
    distribution.alt = `${stats.label} distribution. Rows per range, in ascending order: ${stats.distribution.map((bin) => bin.count).join(", ")}.`;

    const statsList = document.querySelector("#stats");
    for (const [label, value] of [["Minimum", stats.min], ["Average", stats.mean], ["Maximum", stats.max]]) {
      const item = document.createElement("div");
      const term = document.createElement("dt");
      const detail = document.createElement("dd");
      term.textContent = label;
      detail.textContent = value;
      item.append(term, detail);
      statsList.append(item);
    }
  }
}
