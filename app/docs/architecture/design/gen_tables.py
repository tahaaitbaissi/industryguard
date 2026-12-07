# -*- coding: utf-8 -*-
"""Generate every LaTeX table used by the two reports from the model."""
from __future__ import annotations
from pathlib import Path

from model_services import (SERVICES, EVENTS, TOPICS, ACTORS, FUNCTIONAL_REQUIREMENTS,
                            NON_FUNCTIONAL_REQUIREMENTS, ADRS, TECH_MATRIX)
from model_processes import PROCESSES, DETAILED_UC, UC_TABLE
from model_sequences import GLOBAL_UC
from bpmn_specs import PROCESSES as BPMN_PROCESSES

ROOT = Path(__file__).resolve().parent.parent
G1 = ROOT / "sprint1" / "generated"
G2 = ROOT / "sprint2" / "generated"
G1.mkdir(parents=True, exist_ok=True)
G2.mkdir(parents=True, exist_ok=True)


def esc(s) -> str:
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"),
                 ("#", r"\#"), ("_", r"\_"), ("$", r"\$")):
        s = s.replace(a, b)
    return s


def write(name: str, body: str, folder: Path = G1):
    (folder / name).write_text(body.strip() + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- sprint 1
def requirements():
    rows = "\n".join(
        f"{rid} & {esc(name)} & {esc(desc)} & {prio} \\\\"
        for rid, name, desc, prio in FUNCTIONAL_REQUIREMENTS)
    body = r"""\begin{longtable}{@{}p{1.1cm}p{3.6cm}p{8.4cm}p{1.5cm}@{}}
\caption{Exigences fonctionnelles.}\label{tab:rf}\\
\toprule
ID & Exigence & Description & Priorite \\
\midrule
\endfirsthead
\toprule
ID & Exigence & Description & Priorite \\
\midrule
\endhead
""" + rows + r"""
\bottomrule
\end{longtable}"""
    write("requirements.tex", body)


def nfr():
    rows = "\n".join(
        f"{rid} & {esc(name)} & {esc(desc)} & {esc(src)} \\\\"
        for rid, name, desc, src in NON_FUNCTIONAL_REQUIREMENTS)
    body = r"""\begin{longtable}{@{}p{1.5cm}p{3.4cm}p{7.0cm}p{2.7cm}@{}}
\caption{Exigences non fonctionnelles et cibles mesurables.}\label{tab:rnf}\\
\toprule
ID & Qualite & Cible & Justification \\
\midrule
\endfirsthead
\toprule
ID & Qualite & Cible & Justification \\
\midrule
\endhead
""" + rows + r"""
\bottomrule
\end{longtable}"""
    write("nfr.tex", body)


def actors_table():
    rows = "\n".join(f"{esc(name)} & \\texttt{{{esc(code)}}} & {esc(desc)} \\\\"
                     for name, code, desc in ACTORS)
    body = r"""\begin{longtable}{@{}p{4.0cm}p{3.3cm}p{7.0cm}@{}}
\caption{Acteurs du systeme.}\label{tab:acteurs}\\
\toprule
Acteur & Code & Role \\
\midrule
\endfirsthead
\toprule
Acteur & Code & Role \\
\midrule
\endhead
""" + rows + r"""
\bottomrule
\end{longtable}"""
    write("actors.tex", body)


def services_summary():
    rows = "\n".join(
        f"\\texttt{{{s}}} & {esc(v['label'])} & {len(v['endpoints'])} & "
        f"{len(v['publishes'])} & {esc(v['db'].split(' - ')[0])} \\\\"
        for s, v in SERVICES.items())
    body = r"""\begin{longtable}{@{}p{4.3cm}p{3.2cm}c c p{4.2cm}@{}}
\caption{Synthese des dix microservices.}\label{tab:services}\\
\toprule
Service & Domaine & API & Evts & Base de donnees \\
\midrule
\endfirsthead
\toprule
Service & Domaine & API & Evts & Base de donnees \\
\midrule
\endhead
""" + rows + r"""
\bottomrule
\end{longtable}"""
    write("services_summary.tex", body)


def service_cards():
    out = []
    for key, s in SERVICES.items():
        ents = ", ".join(esc(e) for e in s["entities"])
        pubs = ", ".join(esc(e) for e in s["publishes"]) or "---"
        cons = ", ".join(esc(e) for e in s["consumes"]) or "---"
        sync = "; ".join(f"{esc(a)} ({esc(p)})" for a, p, _ in s["sync"]) or "---"
        resp = "\n".join(f"\\item {esc(r)}" for r in s["responsibilities"])
        tech = ", ".join(esc(t) for t in s["tech"])
        out.append(r"""
\begin{tcolorbox}[enhanced, breakable, colback=white, colframe=igblue,
  coltitle=white, fonttitle=\bfseries, title={%s --- %s}]
\textbf{Responsabilite.} %s

\smallskip
\textbf{Responsabilites cles.}
\begin{itemize}[leftmargin=*,itemsep=1pt,topsep=2pt]
%s
\end{itemize}
\textbf{Entites du domaine.} %s

\textbf{Communications sortantes.} %s

\textbf{Evenements publies.} %s

\textbf{Evenements consommes.} %s

\textbf{Donnees.} %s

\textbf{Technologies.} %s

\textbf{Mise a l'echelle.} %s \quad \textbf{SLO.} %s
\end{tcolorbox}
""" % (esc(key), esc(s["label"]), esc(s["purpose"]), resp, ents,
       esc(sync), esc(pubs), esc(cons), esc(s["db"]), tech,
       esc(s["scaling"]), esc(s["slo"])))
    write("service_cards.tex", "\n".join(out))


def comm_matrix():
    keys = list(SERVICES)
    short = [k.replace("-service", "") for k in keys]
    header = " & ".join("\\rotatebox{90}{\\scriptsize " + esc(x) + "}" for x in short)
    rows = []
    for src in keys:
        cells = []
        for dst in keys:
            if src == dst:
                cells.append("\\cellcolor{gray!15}")
                continue
            sync = any(dst.split("-")[0] in c[0] for c in SERVICES[src]["sync"])
            ev = (any(e in SERVICES[dst]["consumes"] for e in SERVICES[src]["publishes"]))
            if sync and ev:
                cells.append("S/A")
            elif sync:
                cells.append("S")
            elif ev:
                cells.append("A")
            else:
                cells.append("--")
        rows.append("\\scriptsize %s & %s \\\\" % (esc(src.replace("-service", "")), " & ".join(cells)))
    body = r"""\begin{table}[H]
\centering
\caption{Matrice des communications. S = appel synchrone (REST/Feign/gRPC), A = evenement asynchrone (Kafka). Lignes = emetteur, colonnes = destinataire.}
\label{tab:comm}
\scriptsize
\setlength{\tabcolsep}{2.5pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{@{}l*{10}{c}@{}}
\toprule
 & """ + header + r""" \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}}
\end{table}"""
    write("comm_matrix.tex", body)


def sync_table():
    rows = []
    for key, s in SERVICES.items():
        for target, proto, purpose in s["sync"]:
            rows.append(f"\\texttt{{{key.replace('-service','')}}} & {esc(target)} & {esc(proto)} & {esc(purpose)} \\\\")
    body = r"""\begin{longtable}{@{}p{3.1cm}p{4.0cm}p{3.4cm}p{4.0cm}@{}}
\caption{Appels synchrones entre services.}\label{tab:sync}\\
\toprule
Appelant & Cible & Protocole & Objet \\
\midrule
\endfirsthead
\toprule
Appelant & Cible & Protocole & Objet \\
\midrule
\endhead
""" + "\n".join(rows) + r"""
\bottomrule
\end{longtable}"""
    write("sync_calls.tex", body)


def technology():
    rows = "\n".join(f"{esc(a)} & {esc(b)} & {esc(c)} \\\\" for a, b, c in TECH_MATRIX)
    body = r"""\begin{longtable}{@{}p{4.2cm}p{6.2cm}p{4.3cm}@{}}
\caption{Matrice technologique (versions a date de decembre 2026).}\label{tab:tech}\\
\toprule
Couche & Technologie & Justification \\
\midrule
\endfirsthead
\toprule
Couche & Technologie & Justification \\
\midrule
\endhead
""" + rows + r"""
\bottomrule
\end{longtable}"""
    write("technology.tex", body)


def adrs():
    out = []
    for aid, title, ctx, dec, cons in ADRS:
        out.append(r"""
\begin{tcolorbox}[enhanced, breakable, colback=white, colframe=igblue!80,
  title={\textbf{%s} --- %s}, fonttitle=\small]
\textbf{Contexte.} %s

\textbf{Decision.} %s

\textbf{Consequences.} %s
\end{tcolorbox}
""" % (aid, esc(title), esc(ctx), esc(dec), esc(cons)))
    write("adrs.tex", "\n".join(out))


# --------------------------------------------------------------------------- sprint 2
def api_catalog():
    out = []
    for key, s in SERVICES.items():
        rows = []
        for method, path, req, resp, codes, role in s["endpoints"]:
            short = esc(path).replace("/api/v1", "")
            rows.append(f"\\texttt{{{esc(method)}}} & \\texttt{{{short}}} & "
                        f"{esc(req)} & {esc(resp)} & {esc(codes)} & {esc(role)} \\\\")
        out.append(r"""
\subsection*{%s --- %s}
\begin{table}[H]
\centering
\caption{Catalogue REST de \texttt{%s}. Les chemins sont relatifs au prefixe \texttt{/api/v1}.}
\label{tab:api-%s}
\scriptsize
\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}L{1.3cm}L{3.3cm}L{3.4cm}L{3.2cm}L{1.7cm}L{1.9cm}@{}}
\toprule
Methode & Chemin & Requete & Reponse & Codes & Role \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
""" % (esc(key), esc(s["label"]), esc(key), key, "\n".join(rows)))
    write("api_catalog.tex", "\n".join(out), G2)


def events_catalog():
    rows = []
    for topic, name, prod, cons, payload, keyf, sem in EVENTS:
        rows.append(f"\\texttt{{{esc(topic)}}} & {esc(name)} & \\texttt{{{esc(prod)}}} & "
                    f"{esc(', '.join(cons))} & {esc(', '.join(payload))} & {esc(sem)} \\\\")
    body = r"""\begin{sidewaystable*}[p]
\centering
\caption{Catalogue des evenements de domaine. La cle de partition garantit l'ordre par agregat.}
\label{tab:events}
\scriptsize
\begin{longtable}{@{}p{4.3cm}p{2.6cm}p{3.0cm}p{4.4cm}p{4.0cm}p{3.0cm}@{}}
\toprule
Topic & Evenement & Producteur & Consommateurs & Charge utile & Semantique \\
\midrule
\endfirsthead
\toprule
Topic & Evenement & Producteur & Consommateurs & Charge utile & Semantique \\
\midrule
\endhead
""" + "\n".join(rows) + r"""
\bottomrule
\end{longtable}
\end{sidewaystable*}"""
    write("events_catalog.tex", body, G2)


def topics_table():
    rows = "\n".join(f"\\texttt{{{esc(t)}}} & {p} & {r} \\\\" for t, p, r, _ in TOPICS)
    body = r"""\begin{table}[H]
\centering
\caption{Topics Kafka: partitions et retention (jours).}
\label{tab:topics}
\small
\begin{tabular}{@{}lcc@{}}
\toprule
Topic & Partitions & Retention \\
\midrule
""" + rows + r"""
\bottomrule
\end{tabular}
\end{table}"""
    write("topics.tex", body, G2)


def uc_table():
    rows = "\n".join(f"{uid} & {esc(name)} & {esc(actor)} & \\texttt{{{esc(svc)}}} \\\\"
                     for uid, name, actor, svc in UC_TABLE)
    body = r"""\begin{longtable}{@{}p{2.2cm}p{5.2cm}p{3.4cm}p{3.2cm}@{}}
\caption{Cas d'utilisation par service (vue synthetique).}\label{tab:ucs}\\
\toprule
ID & Cas d'utilisation & Acteur & Service \\
\midrule
\endfirsthead
\toprule
ID & Cas d'utilisation & Acteur & Service \\
\midrule
\endhead
""" + rows + r"""
\bottomrule
\end{longtable}"""
    write("uc_table.tex", body, G2)


def detailed_uc():
    out = []
    for u in DETAILED_UC:
        def items(xs):
            return "\n".join(f"\\item {esc(x)}" for x in xs)
        out.append(r"""
\begin{tcolorbox}[enhanced, breakable, colback=white, colframe=igblue!80,
  title={\textbf{%s} --- %s}, fonttitle=\small]
\textbf{Acteurs.} %s \quad \textbf{Objectif.} %s

\textbf{Preconditions.}
\begin{itemize}[leftmargin=*,itemsep=0pt,topsep=1pt]
%s
\end{itemize}
\textbf{Scenario nominal.}
\begin{enumerate}[leftmargin=*,itemsep=0pt,topsep=1pt]
%s
\end{enumerate}
\textbf{Variantes.}
\begin{itemize}[leftmargin=*,itemsep=0pt,topsep=1pt]
%s
\end{itemize}
\textbf{Postconditions.} %s
\end{tcolorbox}
""" % (esc(u["id"]), esc(u["title"]), esc(u["actors"]), esc(u["goal"]),
       items(u["pre"]), items(u["main"]), items(u["alt"]), esc(u["post"])))
    write("detailed_uc.tex", "\n".join(out), G2)


def bpmn_table():
    rows = []
    for p, b in zip(PROCESSES, BPMN_PROCESSES):
        rows.append(f"{b['id']} & {esc(p['name'])} & {esc(', '.join(p['actors']))} & "
                    f"{esc(p['trigger'])} \\\\")
    body = r"""\begin{longtable}{@{}p{1.1cm}p{4.2cm}p{5.6cm}p{4.0cm}@{}}
\caption{Processus metiers modelises en BPMN 2.0.}\label{tab:bpmn}\\
\toprule
ID & Processus & Acteurs / services & Declencheur \\
\midrule
\endfirsthead
\toprule
ID & Processus & Acteurs / services & Declencheur \\
\midrule
\endhead
""" + "\n".join(rows) + r"""
\bottomrule
\end{longtable}"""
    write("bpmn_table.tex", body, G2)


def traceability():
    rows = []
    for key, s in SERVICES.items():
        rf = {
            "identity-service": "RF-01, RF-18",
            "asset-service": "RF-02",
            "ingestion-service": "RF-03, RF-04",
            "feature-service": "RF-05",
            "inference-service": "RF-06",
            "alert-service": "RF-07, RF-08",
            "maintenance-service": "RF-09, RF-10",
            "notification-service": "RF-11",
            "reporting-service": "RF-12, RF-13",
            "model-registry-service": "RF-14, RF-15, RF-16",
        }[key]
        ucs = ", ".join(u[0] for u in s["use_cases"])
        ev = ", ".join(s["publishes"]) or "--"
        ents = ", ".join(s["entities"])
        rows.append(f"\\texttt{{{esc(key)}}} & {rf} & {esc(ucs)} & "
                    f"{esc(ev)} & {esc(ents)} \\\\")
    body = r"""{\footnotesize
\begin{longtable}{@{}L{3.1cm}L{1.9cm}L{4.1cm}L{3.5cm}L{3.3cm}@{}}
\caption{Matrice de tracabilite: exigences, cas d'utilisation, evenements et entites.}
\label{tab:trace}\\
\toprule
Service & Exigences & Cas d'utilisation & Evenements publies & Entites \\
\midrule
\endfirsthead
\toprule
Service & Exigences & Cas d'utilisation & Evenements publies & Entites \\
\midrule
\endhead
""" + "\n".join(rows) + r"""
\bottomrule
\end{longtable}}"""
    write("traceability.tex", body, G2)


def coverage():
    t1 = [
        ("T1.1", "Besoins fonctionnels et non fonctionnels", "Sections 2 et 3, tables \\ref{tab:rf} et \\ref{tab:rnf}"),
        ("T1.2", "Acteurs du systeme", "Section 4, table \\ref{tab:acteurs}"),
        ("T1.3", "Domaines metiers et responsabilites", "Section 5, figure context map"),
        ("T1.4", "Decomposition en microservices", "Section 6, figure architecture"),
        ("T1.5", "Responsabilites de chaque service", "Section 7, fiches descriptives"),
        ("T1.6", "Technologies par service", "Section 9, table \\ref{tab:tech}"),
        ("T1.7", "Base de donnees par service", "Section 9, figure data map"),
        ("T1.8", "Communications synchrones", "Section 8, tables \\ref{tab:sync} et \\ref{tab:comm}"),
        ("T1.9", "Communications asynchrones", "Section 8, catalogue d'evenements"),
        ("T1.10", "Services d'infrastructure", "Section 10"),
        ("T1.11", "Strategie de securite", "Section 11"),
        ("T1.12", "Resilience, monitoring, tracabilite", "Section 12"),
        ("T1.13", "Diagramme d'architecture detaille", "Section 6, figures 1 et 2"),
        ("T1.14", "Justification des choix", "Section 13, ADR-01 a ADR-10"),
    ]
    t2 = [
        ("T2.1", "Processus metiers principaux", "Section 2"),
        ("T2.2", "Modelisation BPMN 2.0", "Section 2, figures P1-P4"),
        ("T2.3", "Interventions des microservices", "Section 2, table des couloirs"),
        ("T2.4", "Diagramme global de cas d'utilisation", "Section 3.1"),
        ("T2.5", "Cas d'utilisation par service", "Section 3.2"),
        ("T2.6", "Description textuelle des cas", "Section 3.3"),
        ("T2.7", "Diagramme de classes par service", "Section 4"),
        ("T2.8", "Entites, attributs, associations", "Sections 4 et 5"),
        ("T2.9", "Diagrammes de sequence", "Section 6"),
        ("T2.10", "Interactions synchrones et asynchrones", "Section 6 et 8"),
        ("T2.11", "Schema de donnees par service", "Section 5"),
        ("T2.12", "Contrats d'API REST", "Section 7"),
        ("T2.13", "Evenements, messages, topics", "Section 8"),
        ("T2.14", "Architecture interne", "Section 9"),
        ("T2.15", "Coherence globale", "Section 10, matrice de tracabilite"),
    ]
    def tab(rows, label):
        body = "\n".join(f"{a} & {esc(b)} & {c} \\\\" for a, b, c in rows)
        return r"""\begin{longtable}{@{}p{1.2cm}p{6.6cm}p{6.0cm}@{}}
\caption{Couverture des taches du cahier des charges.}\label{%s}\\
\toprule
Tache & Travail demande & Ou il est traite \\
\midrule
\endfirsthead
\toprule
Tache & Travail demande & Ou il est traite \\
\midrule
\endhead
%s
\bottomrule
\end{longtable}""" % (label, body)
    write("coverage_s1.tex", tab(t1, "tab:cov1"))
    write("coverage_s2.tex", tab(t2, "tab:cov2"), G2)


if __name__ == "__main__":
    requirements(); nfr(); actors_table(); services_summary(); service_cards()
    comm_matrix(); sync_table(); technology(); adrs(); coverage()
    api_catalog(); events_catalog(); topics_table(); uc_table(); detailed_uc()
    bpmn_table(); traceability()
    print("tables written:", len(list(G1.glob('*.tex'))), "sprint1,",
          len(list(G2.glob('*.tex'))), "sprint2")
