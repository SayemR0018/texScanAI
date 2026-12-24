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

function Activity({ entries }: { entries: Entry[] }) {
  const days = new Map<string, number>();
  const bins = () =>
    Array.from({ length: 10 }, (_, i) => ({
      name: `${i * 10}-${i * 10 + 10}`,
      count: 0,
    }));
  const fabric = bins(),
    stitch = bins();
  for (const e of entries) {
    const day = new Date(e.at).toLocaleDateString("sv-SE");
    days.set(day, (days.get(day) ?? 0) + 1);
    const r = e.result;
    const values =
      "detections" in r
        ? r.detections
            .filter((d) => d.confidence >= r.display_threshold)
            .map((d) => d.confidence)
        : [r.top_k[0].probability];
    const target = "detections" in r ? fabric : stitch;
    values.forEach((v) => target[Math.min(9, Math.floor(v * 10))].count++);
  }
  const activity = Array.from(days, ([name, count]) => ({
    name,
    count,
  })).reverse();
  return (
    <>
      {[
        { title: "Displayed fabric boxes by confidence (%)", data: fabric },
        { title: "Stitch crops by top score (%)", data: stitch },
        { title: "Inspections by day", data: activity },
      ]
        .filter(({ data }) => data.some((point) => point.count))
        .map(({ title, data }) => (
          <article key={title}>
            <b>{title}</b>
            <ResponsiveContainer width="100%" height={210}>
              <BarChart data={data}>
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} width={32} />
                <Tooltip />
                <Bar
                  dataKey="count"
                  isAnimationActive={false}
                  fill="var(--accent)"
                  maxBarSize={44}
                />
              </BarChart>
            </ResponsiveContainer>
          </article>
        ))}
    </>
  );
}

function Analysis({
  model: m,
}: {
  model: Awaited<ReturnType<typeof models>>[string];
}) {
  const r = m.evaluation;
  const range = (pair: number[]) =>
    pair.map((v) => `${(v * 100).toFixed(2)}%`).join(" to ");
  const intervals = r.ci.macro
    ? `mAP50 ${range(r.ci.macro.ap50)} / mAP50-95 ${range(r.ci.macro.ap50_95)}`
    : `Accuracy ${range(r.ci.accuracy!)} / Macro-F1 ${range(r.ci.macro_f1!)}`;
  const history = m.history.map((row) => ({
    epoch: row.epoch,
    train: row.train_loss ?? row["train/box_loss"],
    validation: row.valid_loss ?? row["val/box_loss"],
  }));
  const [selected, setSelected] = useState(m.classes[0]);
  const [trainingOpen, setTrainingOpen] = useState(false);
  const [curveOpen, setCurveOpen] = useState(false);
  const pr = r.recall_grid?.map((recall, i) => ({
    recall,
    precision: r.per_class[selected].pr50?.[i],
  }));
  return (
    <>
      <p>
        95% image bootstrap: {intervals}. This does not measure transfer to new
        sites or fabrics.
      </p>
      <p>
        {r.map50 !== undefined
          ? "Factory and class are confounded. Extra Hole boxes were observed near DropStitch; small defects can be missed."
          : "Normal crops were not correctly recognized on the held-out fabrics. Do not rely on confidence alone."}
      </p>
      <details onToggle={(e) => setTrainingOpen(e.currentTarget.open)}>
        <summary>Training configuration and learning curves</summary>
        <p>
          {pr ? "Box loss" : "Cross-entropy loss"} / training in teal,
          validation in amber
        </p>
        {trainingOpen && (
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={history}>
              <XAxis dataKey="epoch" />
              <YAxis />
              <Tooltip />
              <Line dataKey="train" dot={false} stroke="var(--accent)" />
              <Line dataKey="validation" dot={false} stroke="#dd983c" />
            </LineChart>
          </ResponsiveContainer>
        )}
        <pre>{JSON.stringify(m.settings ?? m.training, null, 2)}</pre>
      </details>
      {pr && (
        <details onToggle={(e) => setCurveOpen(e.currentTarget.open)}>
          <summary>Precision vs recall at IoU 0.50</summary>
          <div className="tools">
            <select
              aria-label="PR curve class"
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
            >
              {m.classes.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </div>
          {curveOpen && (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={pr}>
                <XAxis dataKey="recall" type="number" domain={[0, 1]} />
                <YAxis domain={[0, 1]} />
                <Tooltip />
                <Line
                  type="stepAfter"
                  dataKey="precision"
                  dot={false}
                  stroke="var(--accent)"
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </details>
      )}
      <small>
        Evaluation release: {r.utc} / {m.version}
      </small>
    </>
  );
}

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
  const [deleteError, setDeleteError] = useState(false);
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
        original display threshold. Each visible fabric box or top stitch label
        counts once. These are predictions, not verified defects.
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
                  {stats.classes.length === 0 && (
                    <p>No displayed predictions.</p>
                  )}
                  <dl className="classCounts">
                    {stats.classes.map(({ name, count }) => (
                      <div key={name}>
                        <dt>{name}</dt>
                        <dd>
                          <progress
                            aria-label={name}
                            max={stats.classes[0].count}
                            value={count}
                          />
                          {count}
                        </dd>
                      </div>
                    ))}
                  </dl>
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
                        isAnimationActive={false}
                        stroke="var(--accent)"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </article>
                <Activity entries={entries} />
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
                {deleteError && (
                  <p role="alert">
                    Could not delete from this browser. Try again.
                  </p>
                )}
                <button
                  className="action"
                  onClick={async () => {
                    try {
                      await erase(selected?.id);
                      dialog.current?.close();
                      await refetch();
                    } catch {
                      setDeleteError(true);
                    }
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
            <button
              className="action"
              onClick={() => {
                setDeleteError(false);
                dialog.current?.close();
              }}
            >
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
                    Test CPU forward only, including first call: median{" "}
                    {r.latency.median_ms.toFixed(1)} ms &middot; p95{" "}
                    {r.latency.p95_ms.toFixed(1)} ms
                  </p>
                  <p>
                    {r.map50 !== undefined
                      ? `Precision and recall use the validation cutoff (${pct(m.threshold)}), IoU 0.50.`
                      : `All crops included. Uncertainty flags start below ${pct(m.threshold)} top score.`}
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
                  <Analysis model={m} />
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
