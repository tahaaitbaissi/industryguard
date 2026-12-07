# -*- coding: utf-8 -*-
"""Emit the repetitive Sprint 2 sections (per-service, per-process, per-sequence)."""
from __future__ import annotations
from pathlib import Path

from model_services import SERVICES
from model_processes import PROCESSES
from model_sequences import SEQUENCES

ROOT = Path(__file__).resolve().parent.parent
G = ROOT / "sprint2" / "generated"
G.mkdir(parents=True, exist_ok=True)

NOTES = {
    "identity-service": ("L'agrégat racine est \\texttt{Tenant}. Un profil utilisateur "
        "appartient à un seul tenant, porte un rôle unique et ne peut être rattaché qu'à "
        "un client API du même tenant. La désactivation est logique, jamais physique."),
    "asset-service": ("La hiérarchie \\texttt{Site} $\\rightarrow$ \\texttt{ProductionLine} "
        "$\\rightarrow$ \\texttt{Asset} $\\rightarrow$ \\texttt{Component} est un agrégat "
        "par branche. Un capteur est lié à un composant du même actif ; un capteur ne peut "
        "être actif que sur une seule liaison à la fois."),
    "ingestion-service": ("\\texttt{Measurement} est immuable. L'unicité porte sur "
        "(capteur, début de fenêtre, checksum) : un doublon renvoie l'identifiant existant. "
        "Un lot ne dépasse pas 1~000 mesures et un lot partiellement invalide est rejeté "
        "en bloc."),
    "feature-service": ("Une définition de features est versionnée et immuable après "
        "publication. Un vecteur référence une fenêtre et un jeu ; sa dimension est fixée "
        "par le jeu. Rejouer un historique produit de nouveaux vecteurs, jamais une "
        "réécriture des anciens."),
    "inference-service": ("\\texttt{Prediction} est immuable et référence la version de "
        "modèle et la version de features utilisées. Les scores somment à 1. Une seule "
        "prédiction est conservée par (mesure, version de modèle)."),
    "alert-service": ("\\texttt{Alert} suit une machine à états stricte : "
        "\\texttt{OPEN} $\\rightarrow$ \\texttt{ACKNOWLEDGED} $\\rightarrow$ "
        "\\texttt{CLOSED}. La clé de déduplication est unique ; une alerte ne peut être "
        "clôturée que si elle a été acquittée ou si l'ordre de travail a été annulé."),
    "maintenance-service": ("\\texttt{WorkOrder} est l'agrégat racine ; il porte les "
        "interventions, les pièces consommées et un feedback unique. Un ordre ne peut "
        "être clôturé sans feedback ; une intervention ne peut chevaucher une autre "
        "intervention du même technicien."),
    "notification-service": ("Un gabarit est unique par (code, canal, locale). Une "
        "notification est idempotente par (gabarit, destinataire, empreinte de charge "
        "utile). Chaque tentative de livraison est journalisée et n'est jamais supprimée."),
    "reporting-service": ("\\texttt{KpiSnapshot} est unique par (actif, période). Un "
        "\\texttt{ReportRun} est immuable et référence l'artefact produit ; un rapport "
        "planifié ne peut pas écraser un rapport déjà généré."),
    "model-registry-service": ("\\texttt{ModelVersion} est unique par (modèle, version) "
        "et immuable après publication. Un seul version est en \\texttt{PRODUCTION} par "
        "modèle ; toute promotion est tracée avec son approbateur et son horodatage."),
}


def write(name, body):
    (G / name).write_text(body.strip() + "\n", encoding="utf-8")


def uc_sections():
    out = []
    for i, key in enumerate(SERVICES, 1):
        s = SERVICES[key]
        ucs = ", ".join(u[1] for u in s["use_cases"])
        label_esc = s["label"].replace("&", "\\&")
        out.append(r"""
\subsection{\texttt{%s} --- %s}
\label{sec:uc-%s}
Les cas d'utilisation couverts sont : %s.

\begin{figure}[H]
\centering
\includegraphics[width=0.62\textwidth,height=0.55\textheight,keepaspectratio]{diagrams/uc_%s.png}
\caption{Cas d'utilisation de \texttt{%s}.}
\label{fig:uc-%s}
\end{figure}
""" % (key, label_esc, key, ucs, key, key, key))
    write("uc_sections.tex", "\n".join(out))


def domain_sections():
    out = []
    for key, s in SERVICES.items():
        ents = ", ".join("\\texttt{%s}" % e for e in s["entities"])
        label_esc = s["label"].replace("&", "\\&")
        out.append(r"""
\subsection{\texttt{%s} --- %s}
\label{sec:domain-%s}
Entités : %s.

%s

\begin{figure}[H]
\centering
\includegraphics[width=0.62\textwidth,height=0.80\textheight,keepaspectratio]{diagrams/class_%s.png}
\caption{Diagramme de classes de \texttt{%s}.}
\label{fig:class-%s}
\end{figure}
""" % (key, label_esc, key, ents, NOTES[key], key, key, key))
    write("domain_sections.tex", "\n".join(out))


def data_sections():
    out = []
    for key, s in SERVICES.items():
        out.append(r"""
\subsection{\texttt{%s}}
\label{sec:data-%s}
Base : %s.

\begin{figure}[H]
\centering
\includegraphics[width=0.60\textwidth,height=0.78\textheight,keepaspectratio]{diagrams/er_%s.png}
\caption{Modèle physique de \texttt{%s} (notation patte d'oie).}
\label{fig:er-%s}
\end{figure}
""" % (key, key, s["db"], key, key, key))
    write("data_sections.tex", "\n".join(out))


def internal_sections():
    out = []
    for key, s in SERVICES.items():
        ctrls, svcs, repos = s["internal"]
        out.append(r"""
\subsection{\texttt{%s}}
\label{sec:internal-%s}
Contrôleurs : %s. Services applicatifs : %s. Référentiels : %s.

\begin{figure}[H]
\centering
\includegraphics[width=0.80\textwidth,height=0.55\textheight,keepaspectratio]{diagrams/internal_%s.png}
\caption{Architecture interne de \texttt{%s} (contrôleur, service, domaine, référentiel,
outbox).}
\label{fig:internal-%s}
\end{figure}
""" % (key, key, ", ".join("\\texttt{%s}" % c for c in ctrls),
       ", ".join("\\texttt{%s}" % c for c in svcs),
       ", ".join("\\texttt{%s}" % c for c in repos),
       key, key, key))
    write("internal_sections.tex", "\n".join(out))


def bpmn_sections():
    out = []
    for p in PROCESSES:
        file_esc = p["file"].replace("_", "\\_")
        steps = "\n".join(f"\\texttt{{{lane}}} & {step} \\\\" for lane, step in p["steps"])
        dec = "\n".join(f"\\item \\textbf{{{q}}} {a}" for q, a in p["decisions"])
        kpis = ", ".join(p["kpis"])
        out.append(r"""
\section{%s --- %s}
\label{sec:%s}

\textbf{Objectif.} %s

\textbf{Déclencheur.} %s \quad \textbf{Résultat.} %s

\textbf{Acteurs et services.} %s

\begin{figure}[H]
\centering
\includegraphics[height=0.90\textheight]{bpmn/%s_vertical.png}
\caption{Processus %s en BPMN 2.0, vue verticale du flux. Le fichier \texttt{%s.bpmn} (couloirs complets) est fourni et s'ouvre dans bpmn.io.}
\label{fig:%s}
\end{figure}

\noindent\begin{minipage}[t]{0.52\textwidth}
\vspace{0pt}\raggedright
\textbf{Déroulement par couloir.}\par\smallskip
\begin{tabular}{@{}L{2.4cm}L{5.0cm}@{}}
\toprule
Couloir & Étape \\
\midrule
%s
\bottomrule
\end{tabular}
\end{minipage}\hfill
\begin{minipage}[t]{0.44\textwidth}
\vspace{0pt}\raggedright
\textbf{Décisions.}\par
\begin{itemize}[leftmargin=*,itemsep=2pt]
%s
\end{itemize}
\textbf{Indicateurs.} %s
\end{minipage}
""" % (p["key"], p["name"], p["key"], p["objective"], p["trigger"],
       p["outcome"], ", ".join(p["actors"]), file_esc, p["key"], file_esc,
       p["key"], steps, dec, kpis))
    write("bpmn_sections.tex", "\n".join(out))


def seq_sections():
    out = []
    for s in SEQUENCES:
        out.append(r"""
\subsection{%s}
\label{sec:%s}
%s

\begin{figure}[H]
\centering
\includegraphics[width=\textwidth,height=0.82\textheight,keepaspectratio]{diagrams/seq_%s.png}
\caption{%s}
\label{fig:%s}
\end{figure}
""" % (s["name"], s["key"], s["caption"], s["key"], s["caption"], s["key"]))
    write("seq_sections.tex", "\n".join(out))


if __name__ == "__main__":
    uc_sections(); domain_sections(); data_sections(); internal_sections()
    bpmn_sections(); seq_sections()
    print("sections written")
