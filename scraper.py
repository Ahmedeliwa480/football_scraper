import requests
from bs4 import BeautifulSoup
import psycopg2
import pandas as pd
from datetime import datetime, timedelta

DB_CONFIG = {
    "host": "localhost",
    "database": "football_db",
    "user": "postgres",
    "password": "1234",
    "port": "5432"
}

def fetch_matches_for_date(date_str):
    url = f"https://www.yallakora.com/match-center?date={date_str}"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "lxml")
    championships = soup.find_all("div", {"class": "matchCard"})

    matches_data = []
    for championship in championships:
        championship_name = championship.find("h2").text.strip()
        matches = championship.find_all("div", {"class": "item"})
        for match in matches:
            team_a = match.find("div", {"class": "teamA"}).text.strip()
            team_b = match.find("div", {"class": "teamB"}).text.strip()
            spans = match.find("div", {"class": "MResult"}).find_all("span")
            match_time = spans[0].text.strip()
            score = f"{spans[0].text.strip()} - {spans[1].text.strip()}" if len(spans) > 1 else "Not started"

            matches_data.append({
                "match_date": date_str,
                "championship": championship_name,
                "team_a": team_a,
                "team_b": team_b,
                "match_time": match_time,
                "score": score
            })
    return matches_data

def save_to_postgres(matches):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        id SERIAL PRIMARY KEY,
        match_date DATE,
        championship TEXT,
        team_a TEXT,
        team_b TEXT,
        match_time TEXT,
        score TEXT,
        UNIQUE (match_date, team_a, team_b)
    )
    """)

    for m in matches:
        cursor.execute("""
            INSERT INTO matches
            (match_date, championship, team_a, team_b, match_time, score)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (match_date, team_a, team_b)
            DO NOTHING
        """, (m['match_date'], m['championship'], m['team_a'], m['team_b'], m['match_time'], m['score']))
    
    conn.commit()
    cursor.close()
    conn.close()
    print("✅ Data saved to PostgreSQL")

def save_to_excel(matches, filename="matches.xlsx"):
    df = pd.DataFrame(matches)
    df.to_excel(filename, index=False)
    print(f"✅ Data saved to Excel file: {filename}")

def main():
    print("📌 Choose fetch type:")
    print("1: Single date")
    print("2: Date range")
    choice = input("Enter your choice: ")

    matches_all = []

    if choice == "1":
        date_str = input("Enter date (YYYY-MM-DD): ")
        matches_all.extend(fetch_matches_for_date(date_str))

    elif choice == "2":
        start_date_str = input("Enter start date (YYYY-MM-DD): ")
        end_date_str = input("Enter end date (YYYY-MM-DD): ")

        start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        delta = (end_date - start_date).days

        for i in range(delta + 1):
            current_date = start_date + timedelta(days=i)
            current_date_str = current_date.strftime("%Y-%m-%d")
            matches_all.extend(fetch_matches_for_date(current_date_str))

    else:
        print("❌ Invalid choice")
        return

    print("\n📌 Choose save location:")
    print("1: PostgreSQL")
    print("2: Excel")
    choice_save = input("Enter your choice: ")

    if choice_save == "1":
        save_to_postgres(matches_all)
    elif choice_save == "2":
        save_to_excel(matches_all)
    else:
        print("❌ Invalid choice")

if __name__ == "__main__":
    main()