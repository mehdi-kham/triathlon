"""Prépa triathlon — suivi de séances, volume et compte à rebours."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
PROFIL_PATH = DATA_DIR / "profil.json"
SEANCES_PATH = DATA_DIR / "seances.csv"

FORMATS = {
    "Sprint": {"natation": "750 m", "velo": "20 km", "course": "5 km"},
    "Olympique": {"natation": "1,5 km", "velo": "40 km", "course": "10 km"},
    "L": {"natation": "3 km", "velo": "80 km", "course": "20 km"},
    "Half": {"natation": "1,9 km", "velo": "90 km", "course": "21,1 km"},
    "Ironman": {"natation": "3,8 km", "velo": "180 km", "course": "42,2 km"},
}
SPORTS = ["Natation", "Vélo", "Course", "Brick", "Renfo", "Repos"]
OBJECTIFS = ["Finir", "Finir à l'aise", "Chrono"]
SEANCE_COLUMNS = ["Date", "Sport", "Duree (min)", "Distance", "Allure", "RPE", "Notes"]
DEFAULT_START = date(2027, 1, 3)


def load_profil() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    defaults = {
        "nom_course": "",
        "date_course": "",
        "date_debut": DEFAULT_START.isoformat(),
        "format": "L",
        "objectif": "Finir",
        "seances_semaine": 5,
    }
    if not PROFIL_PATH.exists():
        save_profil(defaults)
        return defaults
    profil = json.loads(PROFIL_PATH.read_text(encoding="utf-8"))
    for key, value in defaults.items():
        profil.setdefault(key, value)
    return profil


def save_profil(profil: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROFIL_PATH.write_text(json.dumps(profil, ensure_ascii=False, indent=2), encoding="utf-8")


def load_seances() -> pd.DataFrame:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SEANCES_PATH.exists():
        df = pd.DataFrame(columns=SEANCE_COLUMNS)
        df.to_csv(SEANCES_PATH, index=False)
        return df
    df = pd.read_csv(SEANCES_PATH)
    for col in SEANCE_COLUMNS:
        if col not in df.columns:
            df[col] = None
    df = df[SEANCE_COLUMNS].copy()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Duree (min)"] = pd.to_numeric(df["Duree (min)"], errors="coerce").fillna(0)
    df["RPE"] = pd.to_numeric(df["RPE"], errors="coerce")
    return df.dropna(subset=["Date"]).sort_values("Date", ascending=False).reset_index(drop=True)


def save_seances(df: pd.DataFrame) -> None:
    to_save = df[SEANCE_COLUMNS].copy()
    to_save["Date"] = pd.to_datetime(to_save["Date"]).dt.strftime("%Y-%m-%d")
    to_save.to_csv(SEANCES_PATH, index=False)


def parse_date(value: str) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def week_bounds(today: date | None = None) -> tuple[date, date]:
    today = today or date.today()
    start = today - timedelta(days=today.weekday())
    return start, start + timedelta(days=6)


def weekly_plan(format_course: str, semaines_restantes: int | None, seances_semaine: int) -> list[dict]:
    """Plan simple, à ajuster selon la fatigue et les disponibilités."""
    base = {
        "Sprint": [
            ("Natation", 40, "Technique + 800 m"),
            ("Vélo", 60, "Endurance facile"),
            ("Course", 35, "Footing facile"),
            ("Natation", 45, "Séries courtes"),
            ("Brick", 50, "Vélo 30 min + course 15 min"),
            ("Renfo", 30, "Gainage + mobilité"),
            ("Repos", 0, "Récupération"),
        ],
        "Olympique": [
            ("Natation", 50, "Technique + 1 500 m"),
            ("Vélo", 75, "Endurance + 3 x 5 min tempo"),
            ("Course", 45, "Footing + lignes droites"),
            ("Natation", 50, "Allure course"),
            ("Brick", 70, "Vélo 45 min + course 20 min"),
            ("Renfo", 35, "Renfo général"),
            ("Repos", 0, "Récupération"),
        ],
        "L": [
            ("Natation", 55, "Technique + 2 000 m"),
            ("Vélo", 100, "Endurance facile"),
            ("Course", 50, "Footing endurance"),
            ("Natation", 55, "Allure 3 km"),
            ("Brick", 80, "Vélo 55 min + course 20 min"),
            ("Renfo", 35, "Renfo général"),
            ("Repos", 0, "Récupération"),
        ],
        "Half": [
            ("Natation", 60, "Endurance 2 000 m"),
            ("Vélo", 120, "Sortie longue facile"),
            ("Course", 60, "Footing endurance"),
            ("Natation", 55, "Seuil"),
            ("Vélo", 90, "Tempo"),
            ("Brick", 90, "Vélo 60 min + course 25 min"),
            ("Repos", 0, "Récupération"),
        ],
        "Ironman": [
            ("Natation", 70, "Endurance 2 500 m"),
            ("Vélo", 180, "Sortie longue"),
            ("Course", 75, "Sortie longue facile"),
            ("Natation", 60, "Seuil"),
            ("Vélo", 120, "Tempo"),
            ("Brick", 120, "Vélo 80 min + course 30 min"),
            ("Repos", 0, "Récupération"),
        ],
    }
    seances = base.get(format_course, base["L"])[: max(3, min(seances_semaine, 7))]
    if semaines_restantes is not None and semaines_restantes <= 2:
        seances = [
            (sport, max(20, int(duree * 0.6)) if sport != "Repos" else 0, "Affûtage — " + note)
            for sport, duree, note in seances
        ]
    jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    return [
        {"Jour": jours[i], "Sport": sport, "Durée (min)": duree, "Consigne": note}
        for i, (sport, duree, note) in enumerate(seances)
    ]


def inject_css() -> None:
    st.markdown(
        """
        <style>
        @media (max-width: 768px) {
            [data-testid="stMetricValue"] { font-size: 1.2rem !important; }
            .block-container { padding-top: 1rem; padding-left: 1rem; padding-right: 1rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard(profil: dict, seances: pd.DataFrame) -> None:
    st.title("Prépa triathlon")
    start_date = parse_date(profil.get("date_debut", "")) or DEFAULT_START
    race_date = parse_date(profil.get("date_course", ""))
    format_course = profil.get("format", "L")
    distances = FORMATS.get(format_course, FORMATS["L"])
    today = date.today()

    if profil.get("nom_course") and race_date:
        st.caption(f"{profil['nom_course']} — {race_date.strftime('%d/%m/%Y')}")
    elif race_date:
        st.caption(f"Triathlon {format_course} — {race_date.strftime('%d/%m/%Y')}")
    elif profil.get("nom_course"):
        st.caption(profil["nom_course"])
    else:
        st.caption("Renseigne ta course dans l'onglet Profil pour personnaliser le suivi.")

    jours_debut = (start_date - today).days
    jours_course = (race_date - today).days if race_date else None

    c1, c2, c3, c4 = st.columns(4)
    if jours_debut > 0:
        c1.metric("Début dans", f"{jours_debut} j")
    else:
        c1.metric("Jours de prépa", str((today - start_date).days + 1))
    c2.metric("Jours avant course", "—" if jours_course is None else str(max(jours_course, 0)))
    start, end = week_bounds()
    if seances.empty:
        volume = 0
        nb = 0
    else:
        mask = (seances["Date"].dt.date >= start) & (seances["Date"].dt.date <= end)
        semaine = seances[mask]
        volume = int(semaine["Duree (min)"].sum())
        nb = int((semaine["Sport"] != "Repos").sum())
    c3.metric("Volume semaine", f"{volume} min")
    c4.metric("Séances semaine", str(nb))

    st.subheader("Distances cibles")
    d1, d2, d3 = st.columns(3)
    d1.metric("Natation", distances["natation"])
    d2.metric("Vélo", distances["velo"])
    d3.metric("Course", distances["course"])

    if today < start_date:
        st.info(
            f"L'entraînement commence le {start_date.strftime('%d/%m/%Y')}. "
            "D'ici là : matériel, créneaux piscine, et premier footing facile."
        )
    elif jours_course is not None:
        semaines = jours_course // 7
        if jours_course < 0:
            st.success("Course passée. Tu peux archiver cette prépa ou préparer la suivante.")
        elif semaines <= 2:
            st.info("Phase d'affûtage : baisse le volume, garde un peu d'intensité.")
        elif semaines <= 6:
            st.info("Phase spécifique : rapproche les séances du rythme course.")
        else:
            st.info("Phase de construction : régularité avant intensité.")
    else:
        st.info("Prépa en cours. Ajoute la date de course dans Profil pour le compte à rebours.")

    st.subheader("Dernières séances")
    if seances.empty:
        st.info("Aucune séance enregistrée pour le moment.")
    else:
        display = seances.head(8).copy()
        display["Date"] = display["Date"].dt.strftime("%d/%m/%Y")
        st.dataframe(display, hide_index=True, use_container_width=True)

    if not seances.empty:
        chart = seances.copy()
        chart["Semaine"] = chart["Date"].dt.to_period("W").dt.start_time
        volume_hebdo = chart.groupby("Semaine")["Duree (min)"].sum().sort_index()
        st.subheader("Volume hebdomadaire")
        st.bar_chart(volume_hebdo, color="#0F766E")


def render_seances(seances: pd.DataFrame, profil: dict) -> pd.DataFrame:
    st.title("Séances")
    start_date = parse_date(profil.get("date_debut", "")) or DEFAULT_START
    st.caption(
        f"Ajoute une séance après l'entraînement. Début de prépa : {start_date.strftime('%d/%m/%Y')}."
    )

    with st.form("ajout_seance", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        default_day = max(date.today(), start_date)
        jour = col1.date_input("Date", value=default_day)
        sport = col2.selectbox("Sport", SPORTS)
        duree = col3.number_input("Durée (min)", min_value=0, max_value=600, value=45, step=5)
        col4, col5, col6 = st.columns(3)
        distance = col4.text_input("Distance", placeholder="ex. 1 500 m ou 20 km")
        allure = col5.text_input("Allure", placeholder="ex. 1:50/100 m ou 5:30/km")
        rpe = col6.slider("RPE (effort ressenti)", min_value=1, max_value=10, value=5)
        notes = st.text_input("Notes", placeholder="sensations, matériel, météo…")
        submitted = st.form_submit_button("Enregistrer la séance", use_container_width=True)

    if submitted:
        nouvelle = pd.DataFrame(
            [
                {
                    "Date": pd.Timestamp(jour),
                    "Sport": sport,
                    "Duree (min)": int(duree),
                    "Distance": distance,
                    "Allure": allure,
                    "RPE": int(rpe),
                    "Notes": notes,
                }
            ]
        )
        seances = pd.concat([nouvelle, seances], ignore_index=True)
        save_seances(seances)
        st.success("Séance enregistrée.")
        st.rerun()

    st.subheader("Historique")
    if seances.empty:
        st.info("Pas encore de séance.")
        return seances

    edited = st.data_editor(
        seances,
        num_rows="dynamic",
        hide_index=True,
        use_container_width=True,
        column_config={
            "Date": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
            "Sport": st.column_config.SelectboxColumn("Sport", options=SPORTS),
            "Duree (min)": st.column_config.NumberColumn("Durée (min)", min_value=0, step=5),
            "RPE": st.column_config.NumberColumn("RPE", min_value=1, max_value=10, step=1),
        },
        key="editeur_seances",
    )
    edited["Date"] = pd.to_datetime(edited["Date"], errors="coerce")
    comparable = edited.dropna(subset=["Date"]).reset_index(drop=True)
    current = seances.reset_index(drop=True)
    if not comparable.equals(current):
        save_seances(comparable)
        st.toast("Historique mis à jour.")
        st.rerun()
    return seances


def render_plan(profil: dict) -> None:
    st.title("Plan de la semaine")
    start_date = parse_date(profil.get("date_debut", "")) or DEFAULT_START
    race_date = parse_date(profil.get("date_course", ""))
    semaines = ((race_date - date.today()).days // 7) if race_date else None

    if date.today() < start_date:
        st.info(f"Le plan démarre le {start_date.strftime('%d/%m/%Y')}. Voici la première semaine type.")

    plan = weekly_plan(
        profil.get("format", "L"),
        semaines,
        int(profil.get("seances_semaine", 5)),
    )
    st.caption("Plan de départ, à adapter selon ta fatigue, ton niveau et tes disponibilités.")
    st.dataframe(pd.DataFrame(plan), hide_index=True, use_container_width=True)
    st.markdown(
        """
        **Repères simples**
        - 80 % du volume en facile
        - 1 séance un peu plus intense par sport
        - 1 brick par semaine dès que possible
        - 1 jour de repos réel
        """
    )


def render_profil(profil: dict) -> None:
    st.title("Profil course")
    nom = st.text_input("Nom de la course", value=profil.get("nom_course", ""))
    date_debut = st.date_input(
        "Début de l'entraînement",
        value=parse_date(profil.get("date_debut", "")) or DEFAULT_START,
    )
    date_actuelle = parse_date(profil.get("date_course", "")) or (date_debut + timedelta(days=90))
    date_course = st.date_input("Date de la course", value=date_actuelle)
    format_course = st.selectbox(
        "Format",
        options=list(FORMATS.keys()),
        index=list(FORMATS.keys()).index(profil.get("format", "L") if profil.get("format", "L") in FORMATS else "L"),
    )
    objectif = st.selectbox(
        "Objectif",
        options=OBJECTIFS,
        index=OBJECTIFS.index(profil.get("objectif", "Finir")) if profil.get("objectif") in OBJECTIFS else 0,
    )
    seances_semaine = st.slider(
        "Séances par semaine",
        min_value=3,
        max_value=7,
        value=int(profil.get("seances_semaine", 5)),
    )

    if st.button("Enregistrer le profil", type="primary", use_container_width=True):
        save_profil(
            {
                "nom_course": nom.strip(),
                "date_course": date_course.isoformat(),
                "date_debut": date_debut.isoformat(),
                "format": format_course,
                "objectif": objectif,
                "seances_semaine": seances_semaine,
            }
        )
        st.success("Profil enregistré.")
        st.rerun()

    distances = FORMATS[format_course]
    st.subheader("Checklist course")
    st.markdown(
        f"""
        - Licence / inscription
        - Combinaison, lunettes, bonnet
        - Vélo révisé, casque, ravitaillement
        - Chaussures course testées
        - Transitions : {distances["natation"]} → {distances["velo"]} → {distances["course"]}
        """
    )


def main() -> None:
    st.set_page_config(page_title="Prépa triathlon", page_icon="🏊", layout="wide")
    inject_css()
    profil = load_profil()
    seances = load_seances()

    st.sidebar.title("🏊 Prépa triathlon")
    page = st.sidebar.radio(
        "Navigation",
        options=["Tableau de bord", "Séances", "Plan", "Profil"],
        label_visibility="collapsed",
    )
    st.sidebar.markdown("---")
    st.sidebar.caption("Données locales dans le dossier data/")

    if page == "Tableau de bord":
        render_dashboard(profil, seances)
    elif page == "Séances":
        render_seances(seances, profil)
    elif page == "Plan":
        render_plan(profil)
    else:
        render_profil(profil)


if __name__ == "__main__":
    main()
