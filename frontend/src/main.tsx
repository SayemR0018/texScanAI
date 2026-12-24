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
import {
  Component,
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/inter/latin-700.css";
import "@fontsource/jetbrains-mono/latin-500.css";
import {
  detect,
  health,
  type Detection,
  type Fabric,
  type Stitch,
  type Result,
} from "./api";
import { remember } from "./store";
import { project } from "./project";
import samples from "./samples.json";
import "./style.css";

const { colors } = samples;
const pct = (n: number) => {
  const rounded = (n * 100).toFixed(1);
  if (n > 0 && rounded === "0.0") return "<0.1%";
  if (n < 1 && rounded === "100.0") return ">99.9%";
  return `${rounded}%`;
};
const client = new QueryClient();
const Home = lazy(() => import("./home"));
class Boundary extends Component<{ children: React.ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <main>
        <h1>Workspace unavailable</h1>
        <p>Reload to try again. Your local inspections are not removed.</p>
        <a href="/inspect">Reload inspection</a>
      </main>
    ) : (
      this.props.children
    );
  }
}
const Records = lazy(() => import("./records"));
const ModelInfo = lazy(() =>
  import("./records").then((m) => ({ default: m.ModelInfo })),
);
function save(result: Result) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(result, null, 2)], { type: "application/json" }),
  );
  a.download = `texscan-${result.request_id}.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

async function exportPng(file: File, items: Detection[]) {
  const image = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(image, 0, 0);
  image.close();
  const font = Math.max(14, Math.round(canvas.width / 55));
  ctx.font = `600 ${font}px Inter`;
  ctx.lineWidth = Math.max(2, font / 7);
  for (const d of items) {
    const [x, y, right, bottom] = d.bbox_xyxy_px;
    ctx.strokeStyle = colors[d.class_id];
    ctx.strokeRect(x, y, right - x, bottom - y);
    const text = `${d.class_name} ${pct(d.confidence)}`;
    const w = ctx.measureText(text).width + 16;
    const left = Math.max(0, Math.min(x, canvas.width - w));
    const top = Math.max(0, y - font - 12);
    ctx.fillStyle = "#101820";
    ctx.fillRect(left, top, w, font + 12);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(text, left + 8, top + font + 2);
  }
  const blob = await new Promise<Blob>((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(Error("Encoding failed")))),
  );
  const link = document.createElement("a");
  link.download = "inspection.png";
  link.href = URL.createObjectURL(blob);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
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
            onFocus={() => focus(i)}
            onBlur={() => focus(-1)}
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
                borderLeftColor: colors[d.class_id],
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

function Inspect({ seam = false }: { seam?: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  const camera = useRef<HTMLInputElement>(null);
  const pending = useRef<AbortController | null>(null);
  const choices = seam ? samples.stitch : samples.fabric;
  const [file, setFile] = useState<File>();
  const [reference, setReference] = useState("");
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Fabric>();
  const [classification, setClassification] = useState<Stitch>();
  const [notice, setNotice] = useState("");
  const [threshold, setThreshold] = useState(0);
  const [active, setActive] = useState(-1);
  const [drag, setDrag] = useState(false);
  const [hidden, setHidden] = useState<number[]>([]);
  const legend = new Map(
    result?.detections.map((d) => [d.class_id, d.class_name]),
  );
  const items =
    result?.detections.filter(
      (d) => d.confidence >= threshold && !hidden.includes(d.class_id),
    ) ?? [];
  useEffect(
    () => () => {
      if (url) URL.revokeObjectURL(url);
    },
    [url],
  );
  useEffect(() => () => pending.current?.abort(), []);
  const scan = useCallback(
    async (source?: File | (typeof choices)[number]) => {
      if (!source || pending.current) return;
      const controller = new AbortController();
      pending.current = controller;
      setBusy(true);
      setError("");
      setReference("");
      setFile(undefined);
      setResult(undefined);
      setHidden([]);
      setClassification(undefined);
      setNotice("");
      setActive(-1);
      setUrl("");
      try {
        let f: File;
        if (source instanceof File) {
          f = source;
        } else {
          const response = await fetch(`/samples/${source.file}`, {
            signal: controller.signal,
          });
          if (!response.ok) throw Error("Sample could not be opened.");
          const blob = await response.blob();
          f = new File([blob], source.file, { type: blob.type });
          setReference(source.label);
        }
        if (!["image/jpeg", "image/png", "image/webp"].includes(f.type)) {
          setError("Choose a JPEG, PNG or WebP image.");
          return;
        }
        if (f.size > 10 * 1024 * 1024) {
          setError("Image exceeds the 10 MiB limit.");
          return;
        }
        setFile(f);
        setUrl(URL.createObjectURL(f));
        const response = await detect(f, seam, controller.signal);
        if ("detections" in response) {
          setResult(response);
          setThreshold(response.display_threshold);
        } else setClassification(response);
        try {
          await remember(f, response);
          await client.invalidateQueries({ queryKey: ["inspections"] });
          setNotice("Saved to browser history.");
        } catch {
          setNotice("Browser storage unavailable. Download the JSON instead.");
        }
      } catch (e) {
        if (controller.signal.aborted) return;
        setError(
          e instanceof DOMException && e.name === "TimeoutError"
            ? "The server took too long. Wait for it to start and retry."
            : e instanceof TypeError
              ? "Cannot reach the inspection server."
              : e instanceof Error
                ? e.message
                : "Inspection failed.",
        );
      } finally {
        pending.current = null;
        setBusy(false);
      }
    },
    [seam],
  );
  useEffect(() => {
    const paste = (e: ClipboardEvent) => {
      if (e.clipboardData?.files.length) void scan(e.clipboardData.files[0]);
    };
    document.addEventListener("paste", paste);
    return () => document.removeEventListener("paste", paste);
  }, [scan]);
  return (
    <main>
      <div className="eyebrow">
        <ScanLine size={16} /> INSPECTION WORKSPACE
      </div>
      <h1>{seam ? "Sewing-stitch crop" : "Fabric surface"}</h1>
      <div className="tools tabs">
        <NavLink end to="/inspect">
          Fabric surface
        </NavLink>
        <NavLink to="/inspect/stitch">Stitch crop</NavLink>
      </div>
      {seam ? (
        <p>
          Use a close-up crop of a single stitch condition. Whole garments are
          out of scope.
        </p>
      ) : (
        <p>
          Locate visible defects in a fabric photo. Review every finding before
          making a quality decision.
        </p>
      )}
      {seam && (
        <p className="warning">
          Research only: the classifier missed every normal crop on the held-out
          fabrics. Do not use it to accept or reject garments.
        </p>
      )}
      <input
        hidden
        ref={input}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        aria-label={seam ? "Stitch image" : "Fabric image"}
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
                  setReference("");
                  setResult(undefined);
                  setClassification(undefined);
                  setNotice("");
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
                <img
                  src={url}
                  alt={seam ? "Uploaded stitch crop" : "Uploaded fabric"}
                />
                <Overlay items={items} active={active} focus={setActive} />
              </div>
            </div>
          ) : (
            <button
              className={`drop ${drag ? "over" : ""}`}
              disabled={busy}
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
              <strong>
                Drop a {seam ? "stitch crop" : "fabric photo"} here
              </strong>
              <span>or paste an image from your clipboard</span>
              <span className="cta">
                Browse files <ArrowUpRight size={17} />
              </span>
              <small>JPEG, PNG or WebP &middot; Up to 10 MiB</small>
            </button>
          )}
          {reference && file && (
            <p className="reference">
              Sample label: <b>{reference}</b>
            </p>
          )}
          <button
            className="camera"
            disabled={busy}
            onClick={() => camera.current?.click()}
          >
            <Camera size={17} /> Take a photo
          </button>
          <input
            ref={camera}
            hidden
            type="file"
            accept="image/*"
            capture="environment"
            onChange={(e) => {
              void scan(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
          {(result || classification || error) && (
            <a className="jump" href="#findings">
              View findings ↓
            </a>
          )}
          <div className="samples">
            <b>Try a sample</b>
            <div>
              {choices.map((sample) => (
                <button
                  key={sample.file}
                  disabled={busy}
                  onClick={() => void scan(sample)}
                  title={`${sample.file} · Reference: ${sample.label}`}
                  aria-label={`Inspect sample ${sample.file}`}
                >
                  <img src={`/samples/${sample.file}`} loading="lazy" alt="" />
                  <small>
                    {sample.file.replace("BDFD9_", "").split(".")[0]}
                  </small>
                </button>
              ))}
            </div>
            <small>
              Held-out test images &middot;{" "}
              {seam ? (
                <a href="https://doi.org/10.17632/6tdthsjgfc.1">
                  StitchingNet, Jung and Kim &middot; CC BY-NC 4.0
                </a>
              ) : (
                <>
                  <a href="https://doi.org/10.17632/z49cc7zvfc.3">
                    BDFD9 v3, Nath et al.
                  </a>{" "}
                  &middot; CC BY 4.0
                </>
              )}
            </small>
          </div>
        </article>
        <article id="findings" tabIndex={-1} aria-live="polite">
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
            <div className="empty" role="status">
              <ScanLine size={32} />
              <b>Inspecting image...</b>
              <progress />
            </div>
          ) : classification ? (
            <div className="results">
              <small>
                {classification.model.name} /{" "}
                {Math.round(classification.inference_ms)} ms
              </small>
              <h2>{classification.predicted_class}</h2>
              {classification.is_uncertain && (
                <b className="warning">
                  Uncertain &middot; manual review recommended
                </b>
              )}
              {classification.top_k.map((d) => (
                <div key={d.class_name}>
                  {d.class_name}
                  <strong>{pct(d.probability)}</strong>
                  <progress value={d.probability} max={1} />
                </div>
              ))}
              <label>
                Any-defect score (uncalibrated){" "}
                <strong>{pct(classification.binary.defect_probability)}</strong>
                <meter
                  min={0}
                  max={1}
                  value={classification.binary.defect_probability}
                />
              </label>
              <p>{classification.notes.join(" ")}</p>
              <button className="action" onClick={() => save(classification)}>
                <FileJson size={17} />
                Download JSON
              </button>
            </div>
          ) : result ? (
            <div className="results">
              <h2>
                {items.length} {items.length === 1 ? "detection" : "detections"}{" "}
                at this cutoff{hidden.length ? " (filtered)" : ""}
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
              <div className="legend">
                {Array.from(legend, ([id, name]) => (
                  <button
                    key={id}
                    aria-pressed={!hidden.includes(id)}
                    onClick={() => {
                      setActive(-1);
                      setHidden((old) =>
                        old.includes(id)
                          ? old.filter((x) => x !== id)
                          : [...old, id],
                      );
                    }}
                  >
                    <i style={{ backgroundColor: colors[id] }} />
                    {name}
                  </button>
                ))}
              </div>
              {items.map((d, i) => (
                <button
                  className={`finding ${active === i ? "active" : ""}`}
                  key={i}
                  onMouseEnter={() => setActive(i)}
                  onMouseLeave={() => setActive(-1)}
                  onFocus={() => setActive(i)}
                  onBlur={() => setActive(-1)}
                  onClick={() => setActive(i)}
                >
                  <i style={{ backgroundColor: colors[d.class_id] }} />
                  <span>
                    {d.class_name}
                    <small>
                      {d.bbox_xyxy_px.map(Math.round).join(", ")} px
                    </small>
                    <small>
                      {pct(d.bbox_xyxy_norm[0])} left,{" "}
                      {pct(d.bbox_xyxy_norm[1])} top &middot;{" "}
                      {pct(
                        (d.bbox_xyxy_norm[2] - d.bbox_xyxy_norm[0]) *
                          (d.bbox_xyxy_norm[3] - d.bbox_xyxy_norm[1]),
                      )}{" "}
                      area
                    </small>
                  </span>
                  <strong>{pct(d.confidence)}</strong>
                </button>
              ))}
              <p>{result.notes.join(" ")}</p>
              <small>
                PNG uses visible boxes. JSON and history retain the original
                response.
              </small>
              <button
                className="action"
                onClick={() =>
                  file &&
                  exportPng(file, items).catch(() =>
                    setNotice("Could not encode image."),
                  )
                }
              >
                Download annotated PNG
              </button>
              <button
                className="action"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(
                      JSON.stringify(result, null, 2),
                    );
                    setNotice("JSON copied.");
                  } catch {
                    setNotice("Clipboard blocked. Use Download JSON.");
                  }
                }}
              >
                Copy JSON
              </button>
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
              <p>
                {seam
                  ? "Predicted stitch classes"
                  : "Boxes and confidence scores"}{" "}
                will appear after inspection.
              </p>
            </div>
          )}
          <div className="privacy">
            <Check size={16} />{" "}
            {notice ||
              "No server storage. This browser saves a thumbnail and the result."}
          </div>
        </article>
      </section>
    </main>
  );
}

function App() {
  const { pathname } = useLocation();
  useEffect(() => {
    document.title = `${pathname.split("/")[1] || "Home"} | TexScan AI`;
  }, [pathname]);
  const [light, setLight] = useState(() => {
    try {
      return localStorage.getItem("theme") === "light";
    } catch {
      return false;
    }
  });
  const { data, isError, isPending } = useQuery({
    queryKey: ["health"],
    queryFn: health,
    retry: 1,
    refetchInterval: 30000,
  });
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 2500);
    return () => clearTimeout(timer);
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = light ? "light" : "dark";
    try {
      localStorage.setItem("theme", light ? "light" : "dark");
    } catch {
      /* Session-only theme. */
    }
  }, [light]);
  return (
    <>
      <header>
        <nav>
          <Link className="logo" to="/">
            <img src="/mark.svg" alt="" />
            TexScan <em>AI</em>
          </Link>
          <div className="links">
            {["inspect", "dashboard", "history", "model", "about"].map(
              (path) => (
                <NavLink key={path} to={`/${path}`}>
                  {path[0].toUpperCase() + path.slice(1)}
                </NavLink>
              ),
            )}
          </div>
          <span className="status" role="status">
            {isError
              ? "API offline"
              : !data
                ? "Connecting..."
                : !data.models.fabric?.loaded
                  ? "Detector offline"
                  : !data.models.stitch?.loaded
                    ? "Stitch offline"
                    : "Both models online"}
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
      {isPending && slow && (
        <p className="banner" role="status">
          Waiting for the server. The first request can take longer while the
          models load.
        </p>
      )}
      <Suspense fallback={<main>Loading workspace...</main>}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/inspect" element={<Inspect key="fabric" />} />
          <Route
            path="/inspect/stitch"
            element={<Inspect key="stitch" seam />}
          />
          <Route path="/dashboard" element={<Records dashboard />} />
          <Route path="/history" element={<Records />} />
          <Route path="/model" element={<ModelInfo />} />
          <Route
            path="/about"
            element={
              <main>
                <div className="eyebrow">RESEARCH SCOPE</div>
                <h1>About TexScan AI</h1>
                {(project.team || project.course) && (
                  <p>
                    {[project.team, project.course].filter(Boolean).join(" · ")}
                  </p>
                )}
                <article className="model">
                  <h2>Fabric surface detection</h2>
                  <p>
                    YOLO26 localizes fabric surface defects. Most BDFD9 classes
                    appear at just one factory each. The small test split does
                    not measure transfer to a new factory. Session and handset
                    cues may affect scores. Hole and DropStitch can be hard to
                    distinguish.
                  </p>
                  <a href="https://doi.org/10.17632/z49cc7zvfc.3">
                    Nath et al. / BDFD9 v3 / CC BY 4.0
                  </a>
                </article>
                <article className="model">
                  <h2>Sewing-stitch classification</h2>
                  <p>
                    EfficientNet-B0 classifies close-up stitch crops.
                    StitchingNet used a Raspberry Pi camera, eleven fabrics and
                    one sewing machine. On previously unseen fabrics the
                    classifier missed every Normal crop. It is not a pass/fail
                    test.
                  </p>
                  <a href="https://doi.org/10.17632/6tdthsjgfc.1">
                    Jung and Kim / StitchingNet / CC BY-NC 4.0
                  </a>
                </article>
                <article className="model">
                  <h2>Outside the scope</h2>
                  <p>
                    Neither model checks buttons, takes garment measurements or
                    inspects a whole garment. Always review predictions
                    manually.
                  </p>
                  <a href={`${project.source}/tree/final-review/docs`}>
                    Research documentation
                  </a>
                </article>
              </main>
            }
          />
          <Route
            path="*"
            element={
              <main>
                <h1>Page not found</h1>
                <Link to="/inspect">Return to inspection</Link>
              </main>
            }
          />
        </Routes>
      </Suspense>
      <footer>
        TexScan AI &middot; <a href={project.source}>AGPL-3.0 source</a>{" "}
        &middot; BDFD9 CC BY 4.0 &middot; StitchingNet CC BY-NC 4.0 &middot;
        Non-commercial coursework
      </footer>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <Boundary>
        <App />
      </Boundary>
    </BrowserRouter>
  </QueryClientProvider>,
);
