import requests
import csv
import os

OWNER = "ProjetoIntegradorUFV2025"
REPO = "Equipe-5-ano"
TOKEN = "token"
USERS = ["deciocbarcelos", "BVicentini", "arthurhts1", "jotinha156",
         "larageovana", "nery-b", "pablobomito", "pedronasc00", "tariky-campos"]

headers = {"Accept": "application/vnd.github.v3+json"}
if TOKEN:
    headers["Authorization"] = f"token {TOKEN}"

BASE_URL = f"https://api.github.com/repos/{OWNER}/{REPO}"

def get_user_commits(user):
    branches_url = f"{BASE_URL}/branches"
    resp = requests.get(branches_url, headers=headers)
    if resp.status_code != 200:
        return 0

    branches = [b["name"] for b in resp.json()]
    seen_commits = set()

    for branch in branches:
        url = f"{BASE_URL}/commits"
        params = {"author": user, "sha": branch, "per_page": 100}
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
    q = f"repo:{OWNER}/{REPO} is:issue state:{state} author:{user}"
    url = "https://api.github.com/search/issues"
    resp = requests.get(url, headers=headers, params={"q": q})
    if resp.status_code != 200:
        return 0
    return resp.json().get("total_count", 0)


def get_user_all_prs(user):
    """Conta todos os PRs abertos, fechados ou mergeados pelo usuário"""
    q = f"repo:{OWNER}/{REPO} is:pr author:{user}"
    url = "https://api.github.com/search/issues"
    resp = requests.get(url, headers=headers, params={"q": q})
    if resp.status_code != 200:
        return 0
    return resp.json().get("total_count", 0)


def export_metrics_to_csv(metrics_list, filename):
    """Exporta métricas para CSV dentro da pasta 'MetricasJuniors'"""
    pasta = "MetricasJuniors"
    os.makedirs(pasta, exist_ok=True)  # cria a pasta se não existir
    filepath = os.path.join(pasta, f"{filename}.csv")
    
    with open(filepath, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Usuário", "Commits", "Issues Abertas", "Issues Fechadas", "PRs Totais"])
        for metrics in metrics_list:
            writer.writerow([metrics["user"], metrics["commits"], metrics["issues_abertas"],
                             metrics["issues_fechadas"], metrics["prs_totais"]])
    
    print(f"Métricas exportadas com sucesso para {filepath}")


if __name__ == "__main__":
    all_metrics = []

    for user in USERS:
        commits = get_user_commits(user)
        issues_abertas = get_user_issues(user, "open")
        issues_fechadas = get_user_issues(user, "closed")
        prs_totais = get_user_all_prs(user)

        print(f"\n📊 Métricas de {user} em {OWNER}/{REPO}:")
        print(f"- Commits (todas as branches): {commits}")
        print(f"- Issues Abertas: {issues_abertas}")
        print(f"- Issues Fechadas (criadas pelo usuário): {issues_fechadas}")
        print(f"- PRs Totais (abertos ou fechados): {prs_totais}")
        print("-" * 40)

        all_metrics.append({
            "user": user,
            "commits": commits,
            "issues_abertas": issues_abertas,
            "issues_fechadas": issues_fechadas,
            "prs_totais": prs_totais
        })

    filename_input = input("Digite o nome do arquivo CSV (ex: sprint-0): ").strip()
    export_metrics_to_csv(all_metrics, filename_input)
