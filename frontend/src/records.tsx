import { useQuery } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { erase, labels, records, summarize, type Entry } from "./store";
import { models } from "./api";

function exportList(rows: Entry[], csv: boolean) {
  const cell = (s: string) =>
    `"${(/^[=+\-@\t\r]/.test(s) ? "'" : "") + s.replaceAll('"', '""')}"`;
  const content = csv
    ? [
        "time,file,model,labels,inference_ms",
        ...rows.map((x) =>
          [
            new Date(x.at).toISOString(),
            x.name,
            x.result.model.version,
            labels(x.result).join(";"),
            String(x.result.inference_ms),
          ]
            .map(cell)
            .join(","),
        ),
      ].join("\r\n")
    : JSON.stringify(rows, null, 2);
  const anchor = document.createElement("a");
  anchor.download = `texscan.${csv ? "csv" : "json"}`;
  anchor.href = URL.createObjectURL(
    new Blob([content], { type: csv ? "text/csv" : "application/json" }),
  );
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
}

export default function Records({
  dashboard = false,
}: {
  dashboard?: boolean;
}) {
  const { data, refetch, isError } = useQuery({
    queryKey: ["inspections"],
    queryFn: records,
  });
  const [search, setSearch] = useState("");
  const [module, setModule] = useState("");
  const [date, setDate] = useState("");
  const [label, setLabel] = useState("");
  const [selected, setSelected] = useState<Entry>();
  const [confirm, setConfirm] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const entries = data ?? [];
  const stats = summarize(entries);
  const rows = dashboard
    ? entries.slice(0, 6)
    : entries.filter(
        (x) =>
          (!module ||
            module === ("detections" in x.result ? "fabric" : "stitch")) &&
          (!label || labels(x.result).includes(label)) &&
          (!date || new Date(x.at).toLocaleDateString("sv-SE") === date) &&
          [x.name, x.result.model.version, ...labels(x.result)]
            .join(" ")
            .toLowerCase()
            .includes(search.toLowerCase()),
      );
  const title = dashboard ? "Dashboard" : "History";
  return (
    <main>
      <div className="eyebrow">LOCAL WORKSPACE</div>
      <h1>{title}</h1>
      <p>
        Inspections and thumbnails live only in this browser. Counts use the
        original display threshold.
      </p>
      {isError ? (
        <p role="alert">Browser storage unavailable.</p>
      ) : !data ? (
        <p>Reading inspections...</p>
      ) : !entries.length ? (
        <article className="empty">
          <b>No inspections yet</b>
          <Link className="cta" to="/inspect">
            Inspect an image
          </Link>
        </article>
      ) : (
        <>
          {dashboard ? (
            <>
              <div className="kpis">
                {Object.entries({
                  "Total inspections": stats.n,
                  "Fabric with findings":
                    stats.share === null
                      ? "N/A"
                      : `${(100 * stats.share).toFixed(1)}%`,
                  "Mean inference": `${Math.round(stats.mean!)} ms`,
                  "Most frequent class": stats.classes[0]?.name ?? "None",
                }).map(([k, v]) => (
                  <article key={k}>
                    <small>{k}</small>
                    <h2>{v}</h2>
                  </article>
                ))}
              </div>
              <section className="charts">
                <article>
                  <b>Class distribution</b>
                  <ResponsiveContainer width="100%" height={210}>
                    <BarChart data={stats.classes}>
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} width={30} />
                      <Tooltip />
                      <Bar
                        dataKey="count"
                        fill="var(--accent)"
                        maxBarSize={44}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </article>
                <article>
                  <b>Inference time (ms)</b>
                  <ResponsiveContainer width="100%" height={210}>
                    <LineChart
                      data={entries
                        .slice()
                        .reverse()
                        .map((x) => ({
                          ms: Math.round(x.result.inference_ms),
                          at: new Date(x.at).toLocaleTimeString(),
                        }))}
                    >
                      <XAxis dataKey="at" tick={{ fontSize: 10 }} />
                      <YAxis width={40} />
                      <Tooltip />
                      <Line
                        dataKey="ms"
                        stroke="var(--accent)"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </article>
              </section>
              <h2>Recent inspections</h2>
            </>
          ) : (
            <div className="tools">
              <input
                aria-label="Search inspections"
                placeholder="Search inspections"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <select
                aria-label="Module"
                value={module}
                onChange={(e) => setModule(e.target.value)}
              >
                <option value="">All modules</option>
                <option value="fabric">Fabric</option>
                <option value="stitch">Stitch</option>
              </select>
              <select
                aria-label="Class"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
              >
                <option value="">All classes</option>
                {stats.classes.map((c) => (
                  <option key={c.name}>{c.name}</option>
                ))}
              </select>
              <input
                aria-label="Inspection date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
              />
              <button className="action" onClick={() => exportList(rows, true)}>
                CSV
              </button>
              <button
                className="action"
                onClick={() => exportList(rows, false)}
              >
                JSON
              </button>
              <button
                className="action"
                onClick={() => {
                  setSelected(undefined);
                  setConfirm(true);
                  dialog.current?.showModal();
                }}
              >
                Clear all
              </button>
            </div>
          )}
          {!rows.length && <p>No matching inspections.</p>}
          {rows.map((item) => (
            <button
              key={item.id}
              className="entry"
              onClick={() => {
                setSelected(item);
                setConfirm(false);
                dialog.current?.showModal();
              }}
            >
              <img alt="" src={item.thumbnail} />
              <span>
                {item.name}
                <small>
                  {new Date(item.at).toLocaleString()} /{" "}
                  {item.result.model.version}
                </small>
              </span>
              <b>{labels(item.result).join(", ") || "No detections"}</b>
            </button>
          ))}
          <dialog ref={dialog}>
            {confirm ? (
              <>
                <h2>
                  Delete {selected ? "this inspection" : "all inspections"}?
                </h2>
                <p>This cannot be undone.</p>
                <button
                  className="action"
                  onClick={async () => {
                    await erase(selected?.id);
                    dialog.current?.close();
                    await refetch();
                  }}
                >
                  Confirm deletion
                </button>
              </>
            ) : (
              selected && (
                <>
                  <h2>{selected.name}</h2>
                  <div className="savedPhoto">
                    <img src={selected.thumbnail} alt="Saved inspection" />
                    {"detections" in selected.result &&
                      selected.result.detections.map((d, i) => {
                        const [x, y, r, b] = d.bbox_xyxy_norm;
                        return (
                          d.confidence >=
                            ("display_threshold" in selected.result
                              ? selected.result.display_threshold
                              : 1) && (
                            <div
                              className="box"
                              title={d.class_name}
                              key={i}
                              style={{
                                left: `${100 * x}%`,
                                top: `${100 * y}%`,
                                width: `${(r - x) * 100}%`,
                                height: `${(b - y) * 100}%`,
                                borderColor: "var(--btn)",
                              }}
                            />
                          )
                        );
                      })}
                  </div>
                  <p>
                    {labels(selected.result).join(", ") || "No detections"}{" "}
                    &middot; {selected.result.model.version}
                  </p>
                  <button className="action" onClick={() => setConfirm(true)}>
                    Delete
                  </button>
                </>
              )
            )}
            <button className="action" onClick={() => dialog.current?.close()}>
              Close
            </button>
          </dialog>
        </>
      )}
      {dashboard && <ModelInfo compact />}
    </main>
  );
}

export function ModelInfo({ compact = false }: { compact?: boolean }) {
  const { data, isError } = useQuery({ queryKey: ["models"], queryFn: models });
  const content = (
    <>
      <h2>Model performance (held-out test set)</h2>
      {isError ? (
        <p role="alert">Cannot load evaluation reports.</p>
      ) : !data ? (
        <p>Loading reports...</p>
      ) : (
        Object.values(data).map((m) => {
          const r = m.evaluation;
          const pct = (n: number) => `${(100 * n).toFixed(2)}%`;
          return (
            <article key={m.version} className="model">
              <b>
                {m.name} / {m.dataset.name}
              </b>
              <p>
                {r.map50 !== undefined
                  ? `mAP50 ${pct(r.map50)} / mAP50-95 ${pct(r.map50_95!)}`
                  : `Accuracy ${pct(r.accuracy!)} / Macro-F1 ${pct(r.macro_f1!)}`}
              </p>
              {!compact && (
                <>
                  <p>
                    Input {m.input_size} px &middot;{" "}
                    {r.parameters.toLocaleString()} parameters &middot;{" "}
                    {m.pretrained} &middot; {m.history.length} epochs
                  </p>
                  <small>
                    {m.training_commit.slice(0, 8)} / {m.version}
                  </small>
                  <p>
                    <a href={`https://doi.org/${m.dataset.doi}`}>
                      {m.dataset.doi}
                    </a>{" "}
                    &middot; {m.dataset.license}
                  </p>
                  <p>
                    {Object.entries(m.dataset.split)
                      .map(([k, v]) => `${k}: ${v}`)
                      .join(" / ")}
                  </p>
                  <p>
                    CPU median {r.latency.median_ms.toFixed(1)} ms &middot; p95{" "}
                    {r.latency.p95_ms.toFixed(1)} ms
                  </p>
                  <div className="scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Class</th>
                          <th>Precision</th>
                          <th>Recall</th>
                          <th>{r.map50 !== undefined ? "AP50" : "F1"}</th>
                          <th>Support</th>
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(r.per_class).map(([name, c]) => (
                          <tr key={name}>
                            <td>{name}</td>
                            <td>{pct(c.precision)}</td>
                            <td>{pct(c.recall)}</td>
                            <td>{pct(c.ap50 ?? c["f1-score"]!)}</td>
                            <td>{c.support}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <details>
                    <summary>
                      Confusion matrix &middot; actual rows, predicted columns
                    </summary>
                    <div className="scroll">
                      <table>
                        <thead>
                          <tr>
                            <th>Actual</th>
                            {r.confusion.labels.map((label) => (
                              <th key={label}>{label}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {r.confusion.normalized.map((row, i) => (
                            <tr key={i}>
                              <th>{r.confusion.labels[i]}</th>
                              {row.map((v, j) => (
                                <td
                                  style={{
                                    background: `rgba(34,170,154,${v * 0.65})`,
                                  }}
                                  key={j}
                                >
                                  {pct(v)}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>
                </>
              )}
            </article>
          );
        })
      )}
    </>
  );
  return compact ? (
    content
  ) : (
    <main>
      <h1>Model information</h1>
      {content}
    </main>
  );
}
