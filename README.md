# Prépa triathlon

Application Streamlit sur mesure pour préparer une course : compte à rebours, séances, volume hebdo et plan simple.

Début d'entraînement prévu : **3 janvier 2027**.
Format : **triathlon L** (3 km / 80 km / 20 km).
Course : **20 avril 2027**.

## Lancer

```bash
cd ~/Bureau/triathlon
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
./lancer.sh
```

L'app s'ouvre sur [http://localhost:8503](http://localhost:8503).

## Données

- `data/profil.json` : course, format, objectif, date de début
- `data/seances.csv` : historique des séances
