import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  ArrowUpRight,
  Camera,
  Check,
  Download,
  FileJson,
  ImageUp,
  Moon,
  ScanLine,
  Sun,
  X,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link } from "react-router-dom";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/inter/latin-700.css";
import "@fontsource/jetbrains-mono/latin-500.css";
import { detect, health, type Detection, type Fabric } from "./api";
import "./style.css";

const samples = [
  "0339.webp",
  "0658.jpg",
  "0724.jpg",
  "0200.webp",
  "0151.webp",
  "1047.jpg",
];
const colors = [
  "#56B4E9",
  "#E69F00",
  "#009E73",
  "#CC79A7",
  "#F0E442",
  "#0072B2",
  "#D55E00",
  "#88CCEE",
  "#AA4499",
];
const pct = (n: number) => `${(n * 100).toFixed(1)}%`;
const client = new QueryClient();

function save(result: Fabric) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(result, null, 2)], { type: "application/json" }),
  );
  a.download = `texscan-${result.request_id}.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function Overlay({
  items,
  active,
  focus,
}: {
  items: Detection[];
  active: number;
  focus: (i: number) => void;
}) {
  return (
    <div className="overlay">
      {items.map((d, i) => {
        const [x, y, r, b] = d.bbox_xyxy_norm;
        return (
          <button
            className="box"
            key={i}
            aria-label={`Highlight ${d.class_name}`}
            onClick={() => focus(i)}
            onMouseEnter={() => focus(i)}
            onMouseLeave={() => focus(-1)}
            style={{
              left: `${100 * x}%`,
              top: `${100 * y}%`,
              width: `${(r - x) * 100}%`,
              height: `${(b - y) * 100}%`,
              borderColor: colors[d.class_id],
              opacity: active < 0 || active === i ? 1 : 0.36,
              zIndex: active === i ? 3 : 1,
            }}
          >
            <span
              style={{
                background: colors[d.class_id],
                top: y < 0.12 ? 0 : undefined,
                right: x > 0.65 ? 0 : undefined,
              }}
            >
              {d.class_name} {pct(d.confidence)}
            </span>
          </button>
        );
      })}
    </div>
  );
}

function Inspect() {
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File>();
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Fabric>();
  const [threshold, setThreshold] = useState(0);
  const [active, setActive] = useState(-1);
  const [drag, setDrag] = useState(false);
  const items =
    result?.detections.filter((d) => d.confidence >= threshold) ?? [];
  useEffect(
    () => () => {
      if (url) URL.revokeObjectURL(url);
    },
    [url],
  );
  const scan = useCallback(
    async (f?: File) => {
      if (!f || busy) return;
      setError("");
      setFile(undefined);
      setResult(undefined);
      setActive(-1);
      setUrl("");
      if (!["image/jpeg", "image/png", "image/webp"].includes(f.type)) {
        setError("Choose a JPEG, PNG or WebP image.");
        return;
      }
      if (f.size > 10 * 1024 * 1024) {
        setError("Image exceeds the 10 MB limit.");
        return;
      }
      setFile(f);
      setUrl(URL.createObjectURL(f));
      setBusy(true);
      try {
        const response = await detect(f);
        setResult(response);
        setThreshold(response.display_threshold);
      } catch (e) {
        setError(
          e instanceof TypeError
            ? "Cannot reach the inspection server."
            : e instanceof Error
              ? e.message
              : "Inspection failed.",
        );
      } finally {
        setBusy(false);
      }
    },
    [busy],
  );
  useEffect(() => {
    const paste = (e: ClipboardEvent) => {
      if (e.clipboardData?.files.length) void scan(e.clipboardData.files[0]);
    };
    document.addEventListener("paste", paste);
    return () => document.removeEventListener("paste", paste);
  }, [scan]);
  async function sample(id: string) {
    const name = `BDFD9_${id}`;
    try {
      const res = await fetch(`/samples/${name}`);
      if (!res.ok) throw Error();
      const blob = await res.blob();
      await scan(new File([blob], name, { type: blob.type }));
    } catch {
      setError("Sample could not be opened.");
    }
  }
  return (
    <main>
      <div className="eyebrow">
        <ScanLine size={16} /> INSPECTION WORKSPACE
      </div>
      <h1>Fabric surface</h1>
      <p>
        Locate visible defects in a fabric photo. Review every finding before
        making a quality decision.
      </p>
      <input
        hidden
        ref={input}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        aria-label="Fabric image"
        onChange={(e) => {
          void scan(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
      <section className="workspace">
        <article>
          <div className="bar">
            <b>{file?.name || "Source image"}</b>
            {file && (
              <button
                className="clear"
                disabled={busy}
                aria-label="Remove image"
                onClick={() => {
                  setUrl("");
                  setFile(undefined);
                  setResult(undefined);
                  setError("");
                }}
              >
                <X size={18} />
              </button>
            )}
          </div>
          {url ? (
            <div className="stage">
              <div className="photo">
                <img src={url} alt="Uploaded fabric" />
                <Overlay items={items} active={active} focus={setActive} />
              </div>
            </div>
          ) : (
            <button
              className={`drop ${drag ? "over" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setDrag(true);
              }}
              onDragLeave={() => setDrag(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDrag(false);
                void scan(e.dataTransfer.files[0]);
              }}
              onClick={() => input.current?.click()}
            >
              <ImageUp size={34} strokeWidth={1.5} />
              <strong>Drop a fabric photo here</strong>
              <span>or paste an image from your clipboard</span>
              <span className="cta">
                Browse files <ArrowUpRight size={17} />
              </span>
              <small>JPEG, PNG or WebP &middot; Up to 10 MB</small>
            </button>
          )}
          <label className="camera">
            <Camera size={17} /> Take a photo
            <input
              hidden
              type="file"
              accept="image/*"
              capture="environment"
              onChange={(e) => void scan(e.target.files?.[0])}
            />
          </label>
          <div className="samples">
            <b>Try a sample</b>
            <div>
              {samples.map((id) => (
                <button
                  key={id}
                  disabled={busy}
                  onClick={() => void sample(id)}
                  aria-label={`Inspect sample ${id}`}
                >
                  <img src={`/samples/BDFD9_${id}`} alt="" />
                </button>
              ))}
            </div>
            <small>
              Held-out test images &middot;{" "}
              <a href="https://doi.org/10.17632/z49cc7zvfc.3">
                BDFD9 v3, Nath et al.
              </a>{" "}
              &middot; CC BY 4.0
            </small>
          </div>
        </article>
        <article aria-live="polite">
          <div className="bar">
            <b>Findings</b>
            {result && (
              <small>
                {result.model.name} / {Math.round(result.inference_ms)} ms
              </small>
            )}
          </div>
          {error ? (
            <div className="empty">
              <p role="alert">{error}</p>
              <button
                className="cta"
                onClick={() =>
                  file ? void scan(file) : input.current?.click()
                }
              >
                {file ? "Retry" : "Browse files"}
              </button>
            </div>
          ) : busy ? (
            <div className="empty">
              <ScanLine size={32} />
              <b>Inspecting fabric...</b>
              <progress />
            </div>
          ) : result ? (
            <div className="results">
              <h2>
                {items.length} {items.length === 1 ? "detection" : "detections"}{" "}
                above threshold
              </h2>
              <label>
                Confidence threshold{" "}
                <strong>{Math.round(threshold * 100)}%</strong>
                <input
                  type="range"
                  min={result.conf_floor}
                  max="1"
                  step="0.01"
                  value={threshold}
                  onChange={(e) => {
                    setActive(-1);
                    setThreshold(Number(e.target.value));
                  }}
                />
              </label>
              {items.map((d, i) => (
                <button
                  className={`finding ${active === i ? "active" : ""}`}
                  key={i}
                  onMouseEnter={() => setActive(i)}
                  onMouseLeave={() => setActive(-1)}
                  onClick={() => setActive(i)}
                >
                  <i style={{ backgroundColor: colors[d.class_id] }} />
                  <span>
                    {d.class_name}
                    <small>
                      {d.bbox_xyxy_px.map(Math.round).join(", ")} px
                    </small>
                  </span>
                  <strong>{pct(d.confidence)}</strong>
                </button>
              ))}
              <p>{result.notes.join(" ")}</p>
              <button className="action" onClick={() => save(result)}>
                <FileJson size={17} /> Download JSON <Download size={15} />
              </button>
              <small>
                {result.model.version} / {result.model.sha256_short}
              </small>
            </div>
          ) : (
            <div className="empty">
              <ScanLine size={36} strokeWidth={1.4} />
              <b>Waiting for an image</b>
              <p>Boxes and confidence scores will appear after inspection.</p>
            </div>
          )}
          <div className="privacy">
            <Check size={16} /> Uploads are not saved on the server.
          </div>
        </article>
      </section>
    </main>
  );
}

function App() {
  const [light, setLight] = useState(
    () => localStorage.getItem("theme") === "light",
  );
  const { data, isError } = useQuery({
    queryKey: ["health"],
    queryFn: health,
    retry: 2,
  });
  useEffect(() => {
    document.documentElement.dataset.theme = light ? "light" : "dark";
    localStorage.setItem("theme", light ? "light" : "dark");
  }, [light]);
  return (
    <>
      <header>
        <nav>
          <Link className="logo" to="/">
            <img src="/mark.svg" alt="" />
            TexScan <em>AI</em>
          </Link>
          <span className="status">
            {data?.models.fabric.loaded
              ? "Detector online"
              : isError
                ? "Server unavailable"
                : "Connecting..."}
          </span>
          <button
            className="action"
            aria-label="Toggle theme"
            onClick={() => setLight(!light)}
          >
            {light ? <Moon size={18} /> : <Sun size={18} />}
          </button>
        </nav>
      </header>
      <Inspect />
      <footer>
        TexScan AI &middot;{" "}
        <a
          href={
            import.meta.env.VITE_SOURCE_URL ||
            "https://github.com/SayemR0018/texScanAI"
          }
        >
          AGPL-3.0 source
        </a>{" "}
        &middot; Fabric surface inspection only
      </footer>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
