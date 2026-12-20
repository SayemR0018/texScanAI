import { ArrowUpRight, ImageUp, ScanLine, ScanSearch } from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { Link } from "react-router-dom";
import scores from "./headlines.json";

export default function Home() {
  const reduced = useReducedMotion();
  return (
    <main>
      <section className="hero">
        <motion.div
          initial={reduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.22 }}
        >
          <div className="eyebrow">
            <ScanLine size={18} /> TEXTILE INSPECTION LAB
          </div>
          <h1>
            Find the flaw.
            <br />
            <em>See the evidence.</em>
          </h1>
          <p>
            TexScan AI locates fabric surface defects and classifies close-up
            sewing stitches. Inspect a photo, review the model output, and keep
            a local record.
          </p>
          <div className="tools">
            <Link className="cta" to="/inspect">
              Start inspection <ArrowUpRight size={18} />
            </Link>
            <Link className="action" to="/model">
              Explore models
            </Link>
          </div>
        </motion.div>
        <figure>
          <div className="bar">
            <small>{scores.photo}</small>
            <small>ONNX / {scores.graph}</small>
          </div>
          <img
            width="1100"
            height="825"
            src="/inspection.webp"
            alt="Knot prediction on blue woven fabric"
          />
          <figcaption>
            Example from the held-out test split,{" "}
            <a href="https://doi.org/10.17632/z49cc7zvfc.3">
              BDFD9, Nath et al.
            </a>{" "}
            CC BY 4.0. Resized and annotated.
          </figcaption>
        </figure>
      </section>
      <section className="numbers">
        {Object.entries({
          "Fabric mAP50": scores.map50,
          "Fabric mAP50-95": scores.map,
          "Stitch accuracy": scores.accuracy,
        }).map(([title, value]) => (
          <div key={title}>
            <small>{title} / TEST</small>
            <b>{(100 * value).toFixed(2)}%</b>
          </div>
        ))}
      </section>
      <h2>How inspection works</h2>
      <section className="steps">
        <article>
          <ImageUp />
          <b>Upload</b>
          <p>
            Use a surface photo or a close-up crop. The server does not store
            images.
          </p>
        </article>
        <article>
          <ScanLine />
          <b>Run inference</b>
          <p>
            CPU models return fabric defect locations or the most likely stitch
            classes.
          </p>
        </article>
        <article>
          <ScanSearch />
          <b>Review the result</b>
          <p>
            Explore boxes, adjust the display threshold and export the evidence.
          </p>
        </article>
      </section>
      <p>
        Research use only. The stitch classifier did not recognize normal crops
        on the held-out fabrics. Neither module inspects whole garments, buttons
        or measurements. <Link to="/about">Read the limitations.</Link>
      </p>
    </main>
  );
}
