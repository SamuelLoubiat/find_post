from collections import defaultdict
from datetime import datetime, timezone

import requests

# Remplace par tes informations
UID = ""
SECRET = ""
LOGIN = ""
fav: set[str] = {}


def get_active_location():
    # 1. Obtenir le token d'accès
    auth_url = "https://api.intra.42.fr/oauth/token"
    auth_data = {
        "grant_type": "client_credentials",
        "client_id": UID,
        "client_secret": SECRET
    }

    auth_res = requests.post(auth_url, data=auth_data)
    token = auth_res.json().get("access_token")

    if not token:
        return "Erreur lors de la récupération du token."

    # 2. Requête pour les locations actives
    headers = {"Authorization": f"Bearer {token}"}
    url = f"https://api.intra.42.fr/v2/users/{LOGIN}/locations"

    response = requests.get(url, headers=headers)
    stats = defaultdict(lambda: {"total_time": 0, "sessions": 0})

    if response.status_code == 200:
        locations = response.json()
        if locations:
            for loc in locations:
                host = loc["host"]
                begin_at = datetime.fromisoformat(
                    loc["begin_at"].replace("Z", "+00:00"))

                # Si end_at est nul, la session est encore active, on prend l'heure actuelle
                if loc["end_at"]:
                    end_at = datetime.fromisoformat(
                        loc["end_at"].replace("Z", "+00:00"))
                else:
                    end_at = datetime.now(timezone.utc)

                # Calcul de la durée en secondes
                duration = (end_at - begin_at).total_seconds()

                stats[host]["total_time"] += duration
                stats[host]["sessions"] += 1

            return stats
    else:
        return f"Erreur API : {response.status_code}"


def get_all_logtimes():
    # 1. Obtenir le token (inchangé)
    auth_url = "https://api.intra.42.fr/oauth/token"
    auth_data = {
        "grant_type": "client_credentials",
        "client_id": UID,
        "client_secret": SECRET
    }
    auth_res = requests.post(auth_url, data=auth_data)
    token = auth_res.json().get("access_token")

    if not token:
        return "Erreur token"

    headers = {"Authorization": f"Bearer {token}"}
    stats = defaultdict(lambda: {"total_time": 0, "sessions": 0})

    page = 1
    while True:
        # On demande 100 résultats par page pour aller plus vite
        url = f"https://api.intra.42.fr/v2/users/{LOGIN}/locations?page[size]=100&page[number]={page}"
        response = requests.get(url, headers=headers)

        if response.status_code != 200:
            print(f"Erreur à la page {page}: {response.status_code}")
            break

        locations = response.json()

        # Si la page est vide, on a fini de tout récupérer
        if not locations:
            break

        for loc in locations:
            host = loc["host"]
            # On ignore les sessions sans date de début (théoriquement impossible)
            if not loc["begin_at"]:
                continue

            begin_at = datetime.fromisoformat(
                loc["begin_at"].replace("Z", "+00:00"))

            if loc["end_at"]:
                end_at = datetime.fromisoformat(
                    loc["end_at"].replace("Z", "+00:00"))
            else:
                # Session en cours
                end_at = datetime.now(timezone.utc)

            duration = (end_at - begin_at).total_seconds()
            stats[host]["total_time"] += duration
            stats[host]["sessions"] += 1

        print(f"Page {page} récupérée...")  # Pour voir l'avancement
        page += 1

    return stats


def format_duration(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    return f"{hours}h {minutes}m"


if __name__ == "__main__":
    results = get_all_logtimes()

    if isinstance(results, dict):
        print(f"--- Statistiques de temps par poste pour {LOGIN} ---")
        # Tri par temps passé (du plus long au plus court)
        sorted_stats = sorted(results.items(), key=lambda x: x[1]['total_time'],
                              reverse=True)
        total_session = 0;
        total_time = 0;

        for host, data in sorted_stats:
            total_time += data["total_time"]
            total_session += 1
            if not host in fav:
                duration_str = format_duration(data['total_time'])
                print(
                    f"Poste {host:10} : {duration_str} ({data['sessions']} sessions)")
        print("Total de sessions: ", total_session)
        print("Total de time: ", format_duration(total_time))
    else:
        print(results)
