import Link from "next/link";
import { ScanFace, Leaf, FlaskConical, ArrowUpRight } from "lucide-react";
export default function Home() {
  return (
    <>
      <section className="hero">
        <div className="intro">
          <span className="kicker">SkinFit AI &nbsp; / &nbsp; Daily care</span>
          <h1>
            Get to know
            <br />
            <em>your skin.</em>
          </h1>
          <p>
            Check your photos, read ingredient labels and build a routine that
            fits your day.
          </p>
          <div className="row">
            <Link className="pill" href="/register">
              Build my routine <ArrowUpRight size={18} />
            </Link>
            <Link href="/assistant">Ask Copilot →</Link>
          </div>
        </div>
        <svg
          className="art"
          viewBox="0 0 550 510"
          role="img"
          aria-label="Illustration of rose serum, a cream jar and botanical leaves"
        >
          <defs>
            {[
              ["pink", "#9d164e", "#ffacc5", "#de4879"],
              ["cream", "#c59988", "#fffdf2", "#f8d2c5"],
              ["metal", "#96642f", "#fff2bc", "#dfb456"],
            ].map(([id, a, b, c]) => (
              <linearGradient key={id} id={id}>
                <stop stopColor={a} />
                <stop offset=".24" stopColor={b} />
                <stop offset=".72" stopColor={c} />
                <stop offset="1" stopColor={a} />
              </linearGradient>
            ))}
            <filter id="shade" x="-50%" width="200%">
              <feGaussianBlur stdDeviation="12" />
            </filter>
          </defs>
          <circle cx="293" cy="247" r="223" fill="#f7c7ce" />
          <circle cx="293" cy="247" r="205" stroke="#fff8eb" fill="none" />
          <path
            d="M332 397Q347 164 508 86Q512 280 332 397M342 401Q366 279 546 271Q480 388 342 401"
            fill="#4d8464"
          />
          <path
            d="M338 390L497 107M349 390L524 282"
            stroke="#e4d5a6"
            fill="none"
          />
          <ellipse
            cx="290"
            cy="428"
            rx="211"
            ry="19"
            fill="#8f4955"
            opacity=".32"
            filter="url(#shade)"
          />
          <g transform="rotate(-10 200 265)">
            <rect
              x="175"
              y="47"
              width="58"
              height="114"
              rx="29"
              fill="url(#cream)"
            />
            <rect
              x="147"
              y="122"
              width="114"
              height="69"
              rx="9"
              fill="url(#metal)"
            />
            <rect
              x="118"
              y="185"
              width="172"
              height="239"
              rx="42"
              fill="url(#pink)"
            />
            <path
              d="M137 244V375"
              stroke="#fff"
              opacity=".42"
              strokeWidth="6"
              strokeLinecap="round"
            />
            <g textAnchor="middle" fill="#fff">
              <text x="204" y="282" fontFamily="Georgia" fontSize="33">
                SkinFit
              </text>
              <text x="204" y="310" fontSize="11" letterSpacing="4">
                SERUM
              </text>
              <text x="204" y="387" fontSize="12">
                30 ml
              </text>
            </g>
          </g>
          <rect
            x="240"
            y="295"
            width="232"
            height="145"
            rx="32"
            fill="url(#cream)"
          />
          <rect
            x="238"
            y="275"
            width="236"
            height="60"
            rx="13"
            fill="url(#metal)"
          />
          <g textAnchor="middle" fill="#55283f">
            <text x="356" y="384" fontFamily="Georgia" fontSize="33">
              SkinFit
            </text>
            <text x="356" y="406" fontSize="11" letterSpacing="4">
              CREAM
            </text>
          </g>
        </svg>
      </section>
      <div className="cards">
        {[
          [
            ScanFace,
            "Your skin scan",
            "Check focus and lighting before analysis.",
            "skin-analysis",
          ],
          [
            Leaf,
            "A week of wellness",
            "Plan meals and record daily habits.",
            "wellness",
          ],
          [
            FlaskConical,
            "Inside the label",
            "Look for declared allergy matches.",
            "ingredients",
          ],
        ].map(([Icon, title, copy, path]) => (
          <Link key={String(path)} className="tile" href={"/" + path}>
            <Icon size={30} />
            <h2>{String(title)} ↗</h2>
            {String(copy)}
          </Link>
        ))}
      </div>
    </>
  );
}
