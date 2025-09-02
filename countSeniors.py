import requests
import csv
import os
from datetime import datetime

# 1. Atualize estas variáveis
OWNER = "ProjetoIntegradorUFV2025"
REPO = "Equipe-5-ano"
TOKEN = "token"
USERS = ["DuduO6", "alinec-santos", "Luanatavvares", "aliceLadeira",
         "arthurhts1", "ArthurTBorges", "CarlosMMCosta",
         "EdgarAlvesUFV", "matheus-junio-da-silva"]

# 2. Cabeçalhos de autenticação
headers = {"Accept": "application/vnd.github.v3+json"}
if TOKEN:
    headers["Authorization"] = f"token {TOKEN}"

BASE_URL = f"https://api.github.com/repos/{OWNER}/{REPO}"

# ✅ Pergunta a data inicial
data_inicial = input("Digite a data inicial (AAAA-MM-DD): ").strip()
try:
    datetime.strptime(data_inicial, "%Y-%m-%d")
except ValueError:
    print("❌ Formato inválido! Use AAAA-MM-DD")
    exit()

# ✅ Define a data final como hoje
data_final = datetime.now().strftime("%Y-%m-%d")
print(f"📅 Coletando métricas de {data_inicial} até {data_final}...\n")


def get_user_commits(user):
    """Conta commits de um usuário em todas as branches do repositório"""
    branches_url = f"{BASE_URL}/branches"
    resp = requests.get(branches_url, headers=headers)
    if resp.status_code != 200:
        return 0

    branches = [b["name"] for b in resp.json()]
    seen_commits = set()

    for branch in branches:
        url = f"{BASE_URL}/commits"
        params = {
            "author": user,
            "sha": branch,
            "since": f"{data_inicial}T00:00:00Z",
            "until": f"{data_final}T23:59:59Z",
            "per_page": 100
        }
        page = 1

        while True:
            params["page"] = page
            resp = requests.get(url, headers=headers, params=params)
            if resp.status_code != 200:
                break
            commits = resp.json()
            if not commits:
                break
            for commit in commits:
                seen_commits.add(commit["sha"])
            page += 1

    return len(seen_commits)


def get_user_issues(user, state):
    q = f"repo:{OWNER}/{REPO} type:issue author:{user} state:{state} created:{data_inicial}..{data_final}"
    url = "https://api.github.com/search/issues"
    resp = requests.get(url, headers=headers, params={"q": q})
    if resp.status_code != 200:
        return 0
    return resp.json().get("total_count", 0)


def get_user_prs(user, state):
    q = f"repo:{OWNER}/{REPO} type:pr author:{user} state:{state} created:{data_inicial}..{data_final}"
    url = "https://api.github.com/search/issues"
    resp = requests.get(url, headers=headers, params={"q": q})
    if resp.status_code != 200:
        return 0
    return resp.json().get("total_count", 0)


def get_pr_reviews_and_closures(user):
    """Conta PRs revisados e PRs fechados pelo usuário"""
    url = f"{BASE_URL}/pulls"
    params = {"state": "closed", "per_page": 50}
    page = 1
    reviewed_count = 0
    closed_count = 0

    while True:
        params["page"] = page
        resp = requests.get(url, headers=headers, params=params)
        if resp.status_code != 200:
            break
        prs = resp.json()
        if not prs:
            break

        for pr in prs:
            # PR fechado por alguém
            pr_details = requests.get(pr["issue_url"], headers=headers).json()
            closed_by = pr_details.get("closed_by", {}).get("login")
            closed_at = pr_details.get("closed_at")

            if closed_by and closed_by.lower() == user.lower():
                if closed_at and data_inicial <= closed_at[:10] <= data_final:
                    closed_count += 1

            # PRs revisados
            reviews_url = f"{BASE_URL}/pulls/{pr['number']}/reviews"
            reviews = requests.get(reviews_url, headers=headers).json()
            for review in reviews:
                reviewer = review["user"]["login"]
                submitted_at = review.get("submitted_at")
                if reviewer.lower() == user.lower():
                    if submitted_at and data_inicial <= submitted_at[:10] <= data_final:
                        reviewed_count += 1

        page += 1

    return reviewed_count, closed_count


def get_user_prs_merged(user):
    url = f"{BASE_URL}/pulls"
    params = {"state": "closed", "per_page": 50}
    merged_count = 0
    page = 1

    while True:
        params["page"] = page
        resp = requests.get(url, headers=headers, params=params)
        if resp.status_code != 200:
            break
        prs = resp.json()
        if not prs:
            break
        for pr in prs:
            if pr["user"]["login"].lower() == user.lower():
                pr_details = requests.get(pr["url"], headers=headers).json()
                merged_at = pr_details.get("merged_at")
                if merged_at and data_inicial <= merged_at[:10] <= data_final:
                    merged_count += 1
        page += 1

    return merged_count


def export_metrics_to_csv(metrics_list, filename):
    """Exporta métricas para CSV dentro da pasta 'MetricasSeniors'"""
    pasta = "MetricasSeniors"
    os.makedirs(pasta, exist_ok=True)
    filepath = os.path.join(pasta, f"{filename}.csv")
    
    with open(filepath, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "Usuário", "Commits", "Issues Abertas", "Issues Fechadas", 
            "PRs Abertos", "PRs Fechados", "PRs Mergeados", 
            "PRs Revisados", "PRs Fechados pelo usuário"
        ])
        for metrics in metrics_list:
            writer.writerow([
                metrics["user"],
                metrics["commits"],
                metrics["issues_abertas"],
                metrics["issues_fechadas"],
                metrics["prs_abertos"],
                metrics["prs_fechados"],
                metrics["prs_mergeados"],
                metrics["prs_revisados"],
                metrics["prs_fechados_por_user"]
            ])
    
    print(f"\n✅ Métricas exportadas com sucesso para {filepath}")


if __name__ == "__main__":
    all_metrics = []

    for user in USERS:
        commits = get_user_commits(user)

        issues_abertas = get_user_issues(user, "open")
        issues_fechadas = get_user_issues(user, "closed")

        prs_abertos = get_user_prs(user, "open")
        prs_fechados = get_user_prs(user, "closed")
        prs_mergeados = get_user_prs_merged(user)

        prs_revisados, prs_fechados_por_user = get_pr_reviews_and_closures(user)

        print(f"\n📊 Métricas de {user} em {OWNER}/{REPO}:")
        print(f"- Commits: {commits}")
        print(f"- Issues Abertas: {issues_abertas}")
        print(f"- Issues Fechadas: {issues_fechadas}")
        print(f"- PRs Abertos: {prs_abertos}")
        print(f"- PRs Fechados: {prs_fechados}")
        print(f"- PRs Mergeados: {prs_mergeados}")
        print(f"- ✅ PRs Revisados: {prs_revisados}")
        print(f"- ❌ PRs Fechados pelo usuário: {prs_fechados_por_user}")
        print("-" * 40)

        all_metrics.append({
            "user": user,
            "commits": commits,
            "issues_abertas": issues_abertas,
            "issues_fechadas": issues_fechadas,
            "prs_abertos": prs_abertos,
            "prs_fechados": prs_fechados,
            "prs_mergeados": prs_mergeados,
            "prs_revisados": prs_revisados,
            "prs_fechados_por_user": prs_fechados_por_user
        })

    filename_input = input("Digite o nome do arquivo CSV (ex: sprint-0): ").strip()
    export_metrics_to_csv(all_metrics, filename_input)
