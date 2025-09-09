import streamlit as st
import pandas as pd
import calendar
from datetime import datetime

# Titlul aplicației
st.title("Staff Shift Helper - Monthly Specific Scheduling")

# Încărcare fișier CSV
st.subheader("Încarcă fișierul CSV")
uploaded_file = st.file_uploader("Încarcă fișierul CSV cu indisponibilități specifice", type="csv")

if uploaded_file:
    # Citim fișierul CSV
    df = pd.read_csv(uploaded_file)

    # Convertim coloana de `unavailability` din listă în string pentru compatibilitate
    df["unavailability"] = df["unavailability"].apply(lambda x: str(x).split(",") if pd.notna(x) else [])
    df["unavailability"] = df["unavailability"].apply(lambda x: ",".join(x) if isinstance(x, list) else x)

    # Adăugăm un contor pentru zilele lucrate și pentru zilele consecutive lucrate
    df["days_worked"] = 0
    df["consecutive_days_worked"] = 0

    # Afișăm datele încărcate
    st.subheader("Datele încărcate")
    st.dataframe(df.drop(columns=["days_worked", "consecutive_days_worked"]))
else:
    st.info("Te rog să încarci un fișier CSV pentru a începe.")

# Selectare lună și an
st.subheader("Selectează luna și anul")
year = st.number_input("Anul", min_value=2022, max_value=2100, value=datetime.now().year)
month = st.selectbox("Luna", options=list(range(1, 13)), format_func=lambda x: calendar.month_name[x])

# Setări pentru ture
st.subheader("Setări pentru ture")
required_chefs = st.number_input("Numărul minim de Chefs pe zi", min_value=0, max_value=3, value=1)
required_waiters = st.number_input("Numărul minim de Waiters pe zi", min_value=0, max_value=5, value=2)
required_bartenders = st.number_input("Numărul minim de Bartenders pe zi", min_value=0, max_value=3, value=1)

# Generare program
if st.button("Generează programul"):
    if uploaded_file:  # Verificăm dacă a fost încărcat un fișier
        # Generăm toate zilele din luna selectată
        num_days = calendar.monthrange(year, month)[1]
        days = [f"{day:02d}/{month:02d}/{year}" for day in range(1, num_days + 1)]
        schedule = {day: [] for day in days}

        # Alocăm ture pentru fiecare zi
        for day in days:
            for role, req in [("Chef", required_chefs), ("Waiter", required_waiters), ("Bartender", required_bartenders)]:
                # Selectăm angajații disponibili
                available = df[
                    (df["role"] == role) &
                    (df["unavailability"].apply(lambda x: day not in x.split(",") if isinstance(x, str) else True)) &
                    (df["days_worked"] < 17) &  # Maxim 17 zile lucrate pe lună
                    (df["consecutive_days_worked"] < 2)  # Doar 2 zile consecutive
                ]

                # Verificăm dacă avem suficienți angajați disponibili pentru cerințe
                if len(available) < req:
                    # Dacă nu sunt destui angajați disponibili cu maxim 2 zile consecutive
                    # Permitem o a 3-a zi consecutivă pentru unii angajați
                    backup = df[
                        (df["role"] == role) &
                        (df["unavailability"].apply(lambda x: day not in x.split(",") if isinstance(x, str) else True)) &
                        (df["days_worked"] < 17) &
                        (df["consecutive_days_worked"] == 2)  # Exact 2 zile consecutive lucrate
                    ]
                    
                    # Combinăm angajații disponibili cu backup-ul pentru a acoperi lipsa
                    available = pd.concat([available, backup]).drop_duplicates()

                # Alocăm angajați pentru rolul curent
                chosen = available.sample(min(len(available), int(req)))

                # Distribuim angajații și actualizăm contorii
                for name in chosen["name"]:
                    # Creștem numărul zilelor consecutive lucrate și totalul zilelor lucrate
                    df.loc[df["name"] == name, "consecutive_days_worked"] += 1
                    df.loc[df["name"] == name, "days_worked"] += 1

                # Adăugăm angajații în programul zilei
                schedule[day].extend(list(chosen["name"] + " (" + chosen["role"] + ")"))

            # După alocare, resetăm zilele consecutive lucrate pentru cei care au luat pauză
            df.loc[~df["name"].isin([item.split(" (")[0] for item in schedule[day]]), "consecutive_days_worked"] = 0

            # Adăugăm mesajul NOT COVERED pentru roluri neacoperite
            for role, req in [("Chef", required_chefs), ("Waiter", required_waiters), ("Bartender", required_bartenders)]:
                assigned = sum([1 for person in schedule[day] if role in person])
                if assigned < req:
                    schedule[day].append(f"NOT COVERED: {role} ({int(req) - assigned} missing)")

        # Afișare program
        st.subheader("Program generat")
        schedule_df = pd.DataFrame(dict([(k, pd.Series(v)) for k, v in schedule.items()]))

        # Înlocuim valorile None cu un text descriptiv
        schedule_df = schedule_df.fillna("—")
        st.dataframe(schedule_df)

        # Export program
        st.download_button(
            label="Descarcă programul",
            data=schedule_df.to_csv(index=False),
            file_name="monthly_schedule.csv",
            mime="text/csv",
            key="schedule_download"
        )

        # Afișăm contorul pentru zilele lucrate de fiecare angajat
        st.subheader("Zile lucrate per angajat")
        st.dataframe(df[["name", "role", "days_worked"]])
    else:
        st.error("Te rog să încarci un fișier CSV înainte de a genera programul.")
