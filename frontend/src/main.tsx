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
import "./style.css";

const samples = [
  "0339.webp",
  "0658.jpg",
  "0724.jpg",
  "0200.webp",
  "0151.webp",
  "1047.jpg",
];
const stitchSamples = [
  "K_00_001.jpg",
  "G_01_001.jpg",
  "K_02_001.jpg",
  "G_03_001.jpg",
  "G_05_001.jpg",
  "G_09_001.jpg",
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
const source =
  import.meta.env.VITE_SOURCE_URL || "https://github.com/SayemR0018/texScanAI";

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

function Inspect({ seam = false }: { seam?: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File>();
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
  const scan = useCallback(
    async (f?: File) => {
      if (!f || busy) return;
      setError("");
      setFile(undefined);
      setResult(undefined);
      setHidden([]);
      setClassification(undefined);
      setNotice("");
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
        const response = await detect(f, seam);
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
    [busy, seam],
  );
  useEffect(() => {
    const paste = (e: ClipboardEvent) => {
      if (e.clipboardData?.files.length) void scan(e.clipboardData.files[0]);
    };
    document.addEventListener("paste", paste);
    return () => document.removeEventListener("paste", paste);
  }, [scan]);
  async function sample(id: string) {
    const name = seam ? id : `BDFD9_${id}`;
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
      <h1>{seam ? "Seam / stitch" : "Fabric surface"}</h1>
      <div className="tools tabs">
        <NavLink end to="/inspect">
          Fabric surface
        </NavLink>
        <NavLink to="/inspect/stitch">Seam / stitch</NavLink>
      </div>
      {seam ? (
        <p>
          Use a close-up stitch crop like StitchingNet. Images are resized to
          224 x 224. Whole garments are out of scope.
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
              {(seam ? stitchSamples : samples).map((id) => (
                <button
                  key={id}
                  disabled={busy}
                  onClick={() => void sample(id)}
                  aria-label={`Inspect sample ${id}`}
                >
                  <img src={`/samples/${seam ? "" : "BDFD9_"}${id}`} alt="" />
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
                Defect probability{" "}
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
                above threshold{hidden.length ? " (filtered)" : ""}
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
            {notice || "Uploads are not saved on the server."}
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
  const [light, setLight] = useState(
    () => localStorage.getItem("theme") === "light",
  );
  const { data, isError, isPending } = useQuery({
    queryKey: ["health"],
    queryFn: health,
    retry: 2,
  });
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 2500);
    return () => clearTimeout(timer);
  }, []);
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
          <div className="links">
            {["inspect", "dashboard", "history", "model", "about"].map(
              (path) => (
                <NavLink key={path} to={`/${path}`}>
                  {path[0].toUpperCase() + path.slice(1)}
                </NavLink>
              ),
            )}
          </div>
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
      {isPending && slow && (
        <p className="banner" role="status">
          Server is waking up. The first request can take about a minute.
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
                <article className="model">
                  <h2>Fabric surface detection</h2>
                  <p>
                    YOLO26 detects fabric surface defects, not garments. Seven
                    of the nine BDFD9 classes come from a single factory.
                    Session and handset effects can inflate performance. Hole
                    and DropStitch may be ambiguous.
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
                    one sewing machine. This is not a whole-garment inspector.
                  </p>
                  <a href="https://doi.org/10.17632/6tdthsjgfc.1">
                    Jung and Kim / StitchingNet / CC BY-NC 4.0
                  </a>
                </article>
                <article className="model">
                  <h2>Future work</h2>
                  <p>
                    No verified open dataset was available for missing buttons,
                    button-hole defects, garment measurements or dimensions, or
                    whole-garment localization. None is implemented.
                  </p>
                  <a href={`${source}/tree/main/docs`}>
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
        TexScan AI &middot;{" "}
        <a
          href={
            import.meta.env.VITE_SOURCE_URL ||
            "https://github.com/SayemR0018/texScanAI"
          }
        >
          AGPL-3.0 source
        </a>{" "}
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
