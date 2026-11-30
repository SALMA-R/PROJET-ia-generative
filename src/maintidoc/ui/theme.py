"""MaintiDoc — système de thème professionnel industriel.

Palette :
  Primaire   #1e3a5f  (bleu nuit)
  Accent     #2563eb  (bleu professionnel)
  Surface    #f8fafc  (blanc cassé — clair) / #0f172a (sombre)
  Bordure    #e2e8f0  (clair) / rgba(255,255,255,0.08) (sombre)
  Succès     #059669
  Alerte     #d97706
  Erreur     #dc2626
"""


def inject_css() -> str:
    """Return the full CSS block to inject via st.markdown(unsafe_allow_html)."""
    return """<style>
/* ================================================================
   MaintiDoc — Industrial SaaS Theme
   ================================================================ */

/* ---------- Global layout ---------- */
.block-container {
  padding-top: 1rem !important;
  max-width: 1280px;
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
}
section[data-testid="stSidebar"] .stMarkdown p,
section[data-testid="stSidebar"] .stMarkdown li,
section[data-testid="stSidebar"] label {
  color: #cbd5e1 !important;
}

/* ---------- Metric cards ---------- */
div[data-testid="stMetric"] {
  background: linear-gradient(135deg, #1e3a5f 0%, #1e40af 100%);
  border: none;
  border-radius: 14px;
  padding: 1rem 1.1rem;
  box-shadow: 0 4px 14px rgba(30,58,95,0.25);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
div[data-testid="stMetric"]:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(30,58,95,0.35);
}
div[data-testid="stMetricLabel"] > div {
  color: #93c5fd !important;
  font-size: 0.78rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
div[data-testid="stMetricValue"] > div {
  color: #ffffff !important;
  font-size: 1.75rem;
  font-weight: 800;
}

/* ---------- Tabs ---------- */
button[data-baseweb="tab"] {
  font-weight: 600;
  font-size: 0.88rem;
  letter-spacing: 0.01em;
}

/* ---------- Status badges ---------- */
.md-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 12px;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 600;
  white-space: nowrap;
  letter-spacing: 0.01em;
}
.md-badge-green  { background: rgba(5,150,105,0.14);  color: #059669; }
.md-badge-red    { background: rgba(220,38,38,0.14);  color: #dc2626; }
.md-badge-amber  { background: rgba(217,119,6,0.14);  color: #d97706; }
.md-badge-gray   { background: rgba(100,116,139,0.14); color: #64748b; }
.md-badge-blue   { background: rgba(37,99,235,0.14);  color: #2563eb; }

/* ---------- Service card ---------- */
.md-card {
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 12px;
  padding: 1rem 1.2rem;
  margin-bottom: 0.75rem;
  transition: border-color 0.15s ease;
}
.md-card:hover {
  border-color: rgba(37,99,235,0.3);
}
.md-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  font-size: 0.95rem;
  margin-bottom: 0.6rem;
  color: inherit;
}
.md-card-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
  font-size: 0.84rem;
  border-bottom: 1px solid rgba(255,255,255,0.04);
}
.md-card-row:last-child { border-bottom: none; }
.md-card-label { opacity: 0.7; }
.md-card-note {
  margin-top: 0.5rem;
  font-size: 0.78rem;
  opacity: 0.5;
  font-style: italic;
}

/* ---------- Hero banner ---------- */
.md-hero {
  background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 50%, #1e40af 100%);
  border-radius: 16px;
  padding: 1.5rem 2rem;
  margin-bottom: 1.2rem;
  color: white;
}
.md-hero h2 {
  margin: 0 0 0.3rem 0;
  font-size: 1.3rem;
  font-weight: 800;
  color: white !important;
}
.md-hero p {
  margin: 0;
  font-size: 0.88rem;
  opacity: 0.8;
  color: #cbd5e1;
}

/* ---------- Empty state ---------- */
.md-empty {
  text-align: center;
  padding: 2.5rem 1rem;
  opacity: 0.5;
}
.md-empty-icon { font-size: 2.5rem; margin-bottom: 0.5rem; }
.md-empty-text { font-size: 0.9rem; }

/* ---------- Info panel ---------- */
.md-info {
  background: rgba(37,99,235,0.08);
  border-left: 4px solid #2563eb;
  border-radius: 0 10px 10px 0;
  padding: 0.8rem 1.1rem;
  margin: 0.6rem 0;
  font-size: 0.86rem;
  line-height: 1.5;
}

/* ---------- Chat message ---------- */
.md-chat-user {
  background: linear-gradient(135deg, #1e3a5f 0%, #1e40af 100%);
  color: white;
  border-radius: 16px 16px 4px 16px;
  padding: 0.8rem 1.1rem;
  margin: 0.4rem 0;
  max-width: 85%;
  margin-left: auto;
  font-size: 0.9rem;
}
.md-chat-bot {
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 16px 16px 16px 4px;
  padding: 0.8rem 1.1rem;
  margin: 0.4rem 0;
  max-width: 85%;
  font-size: 0.9rem;
  line-height: 1.6;
}

/* ---------- Section header ---------- */
.md-section {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1rem;
  font-weight: 700;
  margin: 1.2rem 0 0.6rem 0;
  padding-bottom: 0.4rem;
  border-bottom: 2px solid rgba(37,99,235,0.2);
}

/* ---------- Scrollable table ---------- */
.md-table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
.md-table th {
  text-align: left;
  padding: 8px 12px;
  background: rgba(37,99,235,0.08);
  font-weight: 600;
  border-bottom: 2px solid rgba(37,99,235,0.2);
}
.md-table td {
  padding: 8px 12px;
  border-bottom: 1px solid rgba(255,255,255,0.05);
}
.md-table tr:hover td {
  background: rgba(37,99,235,0.04);
}

/* ---------- Login card ---------- */
.md-login {
  max-width: 520px;
  margin: 3rem auto;
  text-align: center;
}
.md-login-logo { font-size: 3.5rem; margin-bottom: 0.5rem; }
.md-login-title { font-size: 1.6rem; font-weight: 800; margin-bottom: 0.3rem; }
.md-login-subtitle { font-size: 0.9rem; opacity: 0.6; margin-bottom: 1.5rem; }

/* ---------- Responsive ---------- */
@media (max-width: 768px) {
  div[data-testid="stMetricValue"] > div { font-size: 1.3rem; }
  .md-hero { padding: 1rem 1.2rem; }
  .md-hero h2 { font-size: 1.1rem; }
}
</style>"""
