import { useMemo, useState } from "react";
import { runAnalysis } from "./api";
import type { Analysis, Selection } from "./types";

const fmtPct = (v: number) => `${(v * 100).toFixed(2)}%`;
const fmtMoney = (v: number) => new Intl.NumberFormat("tr-TR", {
  style: "currency", currency: "TRY", maximumFractionDigits: 2
}).format(v);

export default function App() {
  const [home, setHome] = useState("1.85");
  const [draw, setDraw] = useState("3.75");
  const [away, setAway] = useState("4.20");
  const [selection, setSelection] = useState<Selection>("home");
  const [modelProbability, setModelProbability] = useState("57.5");
  const [bankroll, setBankroll] = useState("100000");
  const [kelly, setKelly] = useState("0.25");
  const [result, setResult] = useState<Analysis | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const market = useMemo(() => {
    const values = [Number(home), Number(draw), Number(away)];
    if (values.some(v => !Number.isFinite(v) || v <= 1)) return null;
    const raw = values.map(v => 1 / v);
    const sum = raw.reduce((a, b) => a + b, 0);
    return { raw, sum, normalized: raw.map(v => v / sum) };
  }, [home, draw, away]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(""); setResult(null); setLoading(true);
    try {
      const values = [home, draw, away, modelProbability, bankroll, kelly].map(Number);
      if (values.some(v => !Number.isFinite(v))) throw new Error("Lütfen tüm alanlara geçerli sayısal değer girin.");
      const [h, d, a, p, b, k] = values;
      if ([h, d, a].some(v => v <= 1)) throw new Error("Ondalık oranlar 1'den büyük olmalı.");
      if (p <= 0 || p >= 100) throw new Error("Model olasılığı %0 ile %100 arasında olmalı.");
      if (b <= 0 || k <= 0 || k > 1) throw new Error("Sermaye pozitif, Kelly katsayısı 0 ile 1 arasında olmalı.");
      const data = await runAnalysis({
        home_odds: h, draw_odds: d, away_odds: a, selection,
        model_probability: p / 100, bankroll: b, kelly_fraction: k
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Beklenmeyen hata");
    } finally { setLoading(false); }
  }

  const labels: Record<Selection, string> = { home: "Ev sahibi", draw: "Beraberlik", away: "Deplasman" };

  return <main className="shell">
    <header className="topbar">
      <div className="brand-mark">Q</div>
      <div><div className="brand">QuantEdge</div><div className="eyebrow">FOOTBALL PRICING LAB</div></div>
      <span className="manual-tag">MANUAL MODE</span>
    </header>

    <section className="hero">
      <div className="eyebrow">QUANTITATIVE SPORTS ANALYTICS</div>
      <h1>Price the probability.<br/><span>Measure the edge.</span></h1>
      <p>Manuel 1X2 oranlarını analiz et, piyasa marjını ayıkla ve kendi olasılık tahminini matematiksel olarak değerlendir.</p>
    </section>

    <form className="workspace" onSubmit={submit}>
      <section className="panel">
        <div className="section-head"><div><div className="eyebrow">01 / MARKET INPUT</div><h2>Maç oranları</h2></div><span className="step">1X2</span></div>
        <div className="match-grid">
          <label>Ev sahibi <input value={home} onChange={e=>setHome(e.target.value)} inputMode="decimal"/></label>
          <label>Beraberlik <input value={draw} onChange={e=>setDraw(e.target.value)} inputMode="decimal"/></label>
          <label>Deplasman <input value={away} onChange={e=>setAway(e.target.value)} inputMode="decimal"/></label>
        </div>
        {market && <div className="market-preview">
          <div><span>Overround / marj</span><strong>{((market.sum - 1)*100).toFixed(2)}%</strong></div>
          {(["home","draw","away"] as Selection[]).map((key,i)=><div key={key}><span>{labels[key]} · normalize</span><strong>{fmtPct(market.normalized[i])}</strong></div>)}
        </div>}
        {!market && <p className="hint">Oranlar 1'den büyük ondalık oranlar olmalı.</p>}
      </section>

      <section className="panel">
        <div className="section-head"><div><div className="eyebrow">02 / MODEL INPUT</div><h2>Model varsayımı</h2></div><span className="step">MODEL</span></div>
        <label>Analiz edilecek sonuç
          <select value={selection} onChange={e=>setSelection(e.target.value as Selection)}>
            <option value="home">Ev sahibi</option><option value="draw">Beraberlik</option><option value="away">Deplasman</option>
          </select>
        </label>
        <div className="two-col">
          <label>Model olasılığı (%)<input value={modelProbability} onChange={e=>setModelProbability(e.target.value)} inputMode="decimal"/></label>
          <label>Toplam sermaye (₺)<input value={bankroll} onChange={e=>setBankroll(e.target.value)} inputMode="decimal"/></label>
        </div>
        <label>Kelly katsayısı <select value={kelly} onChange={e=>setKelly(e.target.value)}>
          <option value="0.25">Quarter Kelly · 25%</option><option value="0.5">Half Kelly · 50%</option><option value="1">Full Kelly · 100%</option>
        </select></label>
        <button className="analyze" disabled={loading || !market}>{loading ? "Hesaplanıyor..." : "Analizi çalıştır"} <span>→</span></button>
        {error && <div className="error">{error}</div>}
      </section>
    </form>

    {result && <section className="results">
      <div className="section-head"><div><div className="eyebrow">03 / ANALYSIS OUTPUT</div><h2>Analiz sonucu</h2></div><span className={result.expected_value > 0 ? "status positive":"status negative"}>{result.expected_value > 0 ? "POSITIVE EV":"NON-POSITIVE EV"}</span></div>
      <div className="metric-grid">
        <Metric title="Expected Value" value={fmtPct(result.expected_value)} accent={result.expected_value > 0}/>
        <Metric title="Model probability" value={fmtPct(result.model_probability)}/>
        <Metric title="No-vig market" value={fmtPct(result.market_probability)}/>
        <Metric title="Break-even" value={fmtPct(result.break_even_probability)}/>
      </div>
      <div className="result-details">
        <div><span>Olasılık farkı · modele göre piyasa</span><strong>{(result.probability_edge*100).toFixed(2)} puan</strong></div>
        <div><span>Seçilen oran</span><strong>{result.selected_odds.toFixed(2)}</strong></div>
        <div><span>Full Kelly</span><strong>{fmtPct(result.full_kelly_fraction)}</strong></div>
        <div><span>Uygulanan pozisyon · {fmtPct(result.applied_kelly_fraction)}</span><strong>{fmtMoney(result.suggested_stake)}</strong></div>
      </div>
      <p className="disclaimer">{result.note}</p>
    </section>}

    <footer><span>QUANTEDGE · MVP 0.1.0</span><span>Educational analytics · No live data</span></footer>
  </main>;
}

function Metric({title, value, accent=false}: {title:string; value:string; accent?:boolean}) {
  return <div className="metric"><span>{title}</span><strong className={accent ? "green":""}>{value}</strong></div>;
}
