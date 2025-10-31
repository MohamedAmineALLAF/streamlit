import streamlit as st
import pandas as pd
import os

# Configuration de la page
st.set_page_config(page_title="Analyse Flux Marjane", layout="wide")

# Titre principal
st.title("📦 Analyse des Flux Marjane par Mois et Destination")

parquet_path = os.path.join(os.path.dirname(__file__), "final.parquet")
csv_path = os.path.join(os.path.dirname(__file__), "final.csv")

@st.cache_data(show_spinner=False)
def load_and_prepare_data(data_path):
    """Load data from Parquet (fast) or CSV (fallback)"""
    if data_path.endswith('.parquet'):
        df = pd.read_parquet(data_path)
    else:
        df = pd.read_csv(data_path, sep=';', encoding='utf-8')
        df.columns = df.columns.str.strip()
        df = df.loc[:, ~df.columns.duplicated()]
        df = df.dropna(axis=1, how='all')
        df['Created at'] = pd.to_datetime(df['Created at'].astype(str).str.strip(), dayfirst=True, errors='coerce')
        df['Consignee City'] = df['Consignee City'].astype(str).str.strip().str.upper()
        df['Consignee City'] = df['Consignee City'].replace({'BENI MELAL': 'BENI MELLAL'})
        df['Mois_str'] = df['Created at'].dt.strftime('%Y-%m')
        if 'Current Hub City' in df.columns:
            df['Current Hub City'] = df['Current Hub City'].astype(str).str.strip().str.upper()
    return df

data_file = parquet_path if os.path.exists(parquet_path) else csv_path

if os.path.exists(data_file):
    try:
        file_type = "Parquet (⚡ fast)" if data_file.endswith('.parquet') else "CSV (slower)"
        with st.spinner(f"Chargement données depuis {file_type}, veuillez patienter..."):
            df = load_and_prepare_data(data_file)
            all_months = sorted(df['Mois_str'].dropna().unique(), key=lambda x: pd.to_datetime(x, format='%Y-%m'))
            months_to_use = all_months[-13:] if len(all_months) > 12 else all_months

            villes_specifiques = ['SETTAT', 'BERRECHID', 'BENI MELLAL', 'KHOURIBGA', 'OUJDA']

            # Résumé par ville
            summary_rows = []
            for mois in months_to_use:
                row = {'Mois': mois}
                df_month = df[df['Mois_str'] == mois]
                total_volume = len(df_month)
                row['Volume Total'] = total_volume
                for ville in villes_specifiques:
                    ville_volume = len(df_month[df_month['Consignee City'] == ville])
                    row[ville] = ville_volume
                    row[f'% {ville}'] = f"{(ville_volume / total_volume * 100):.1f}%" if total_volume > 0 else "0.0%"
                summary_rows.append(row)
            df_summary = pd.DataFrame(summary_rows)

            st.subheader("📋 Volume et Pourcentage par Ville (12 derniers mois)")
            st.dataframe(df_summary, use_container_width=True)

            # Bar chart par destination
            df_chart = df_summary.melt(
                id_vars=['Mois'],
                value_vars=villes_specifiques,
                var_name='Ville',
                value_name='Volume'
            )
            st.subheader("📊 Volume par Destination (12 derniers mois)")
            st.bar_chart(
                data=df_chart.pivot(index='Mois', columns='Ville', values='Volume'),
                use_container_width=True
            )

            # Analytics par hub
            st.subheader("🏢 Volume par Hub (12 derniers mois)")
            if 'Current Hub City' in df.columns:
                hub_monthly = (
                    df[df['Mois_str'].isin(months_to_use)]
                    .groupby(['Mois_str', 'Current Hub City'])
                    .size()
                    .reset_index(name='Volume')
                )
                df_hub_pivot = hub_monthly.pivot(index='Mois_str', columns='Current Hub City', values='Volume').fillna(0).astype(int)
                st.dataframe(df_hub_pivot, use_container_width=True)
                st.bar_chart(df_hub_pivot, use_container_width=True)
            else:
                st.info("La colonne 'Current Hub City' n'existe pas dans votre fichier.")

    except Exception as e:
        st.error(f"Erreur lors du traitement du fichier: {e}")

else:
    st.error("❌ Les fichiers final.parquet ou final.csv sont introuvables.")
    st.info("1. Placez votre fichier final.csv dans le même dossier que cette application")
    st.info("2. Exécutez le script scripts/convert_csv_to_parquet.py pour générer final.parquet")
    st.info("3. Rechargez cette page")
