import sqlite3
import json
import os
import re

DB_FILE = "mnemosyne.db"

chemin_script = os.path.dirname(os.path.abspath(__file__))

DOSSIER_DATA = os.path.join(chemin_script, "static", "data")

DB_FILE = os.path.join(chemin_script, "mnemosyne.db")

def get_db_connection():

    conn = sqlite3.connect(DB_FILE)
    return conn

def initialiser_bdd():

    conn = get_db_connection()
    cursor = conn.cursor()

    script_creation = """
    CREATE TABLE IF NOT EXISTS DEPARTEMENT (
        id_departement INTEGER PRIMARY KEY,
        acronyme TEXT
    );

    CREATE TABLE IF NOT EXISTS FORMATION (
        id_formation INTEGER PRIMARY KEY,
        id_departement INTEGER NOT NULL,
        acronyme TEXT,
        titre TEXT,
        FOREIGN KEY (id_departement) REFERENCES DEPARTEMENT(id_departement)
    );

    CREATE TABLE IF NOT EXISTS SEMESTRE_INSTANCE (
        id_formsemestre INTEGER PRIMARY KEY,
        id_formation INTEGER NOT NULL,
        numero_semestre INTEGER NOT NULL,
        annee_scolaire INTEGER NOT NULL,
        modalite TEXT,
        date TEXT,
        FOREIGN KEY (id_formation) REFERENCES FORMATION(id_formation)
    );

    CREATE TABLE IF NOT EXISTS ETUDIANT (
        id_etudiant TEXT PRIMARY KEY,
        code_nip TEXT,
        code_ine TEXT
    );

    CREATE TABLE IF NOT EXISTS PARCOURS (
        id_etudiant TEXT,
        id_formsemestre INTEGER,
        decision_annee TEXT,
        decision_semestre TEXT,
        etat_inscription TEXT,
        PRIMARY KEY (id_etudiant, id_formsemestre),
        FOREIGN KEY (id_etudiant) REFERENCES ETUDIANT(id_etudiant),
        FOREIGN KEY (id_formsemestre) REFERENCES SEMESTRE_INSTANCE(id_formsemestre)
    );
    """
    cursor.executescript(script_creation)
    conn.commit()

    conn.close()
    print("Insert fait !")

def importer_departements():
    print("Import des Départements")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        chemin_fichier = os.path.join(DOSSIER_DATA, "departements.json")

        with open(chemin_fichier, 'r', encoding='utf-8') as f:
            data_json = json.load(f)

        sql = "INSERT OR IGNORE INTO DEPARTEMENT (id_departement, acronyme) VALUES (?, ?)"

        nb_ligne = 0
        for dept in data_json:

            valeurs = (
                dept['id'],
                dept['acronym']
            )

            cursor.execute(sql, valeurs)
            nb_ligne += 1

        conn.commit()
        print(f" Importation réussi : {nb_ligne} départements ont été importés !")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def importer_formations():
    print("Import des Formations")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        chemin_fichier = os.path.join(DOSSIER_DATA, "formations.json")

        with open(chemin_fichier, 'r', encoding='utf-8') as f:
            data_json = json.load(f)

        sql = "INSERT OR IGNORE INTO FORMATION (id_formation, id_departement, acronyme, titre) VALUES (?, ?, ?, ?)"

        nb_lignes = 0
        for formation in data_json:

            if "BUT" in formation['acronyme'] :

                valeurs = (
                    formation['id'],
                    formation['dept_id'],
                    formation['acronyme'],
                    formation['titre']
                )

                cursor.execute(sql, valeurs)
                nb_lignes += 1

        conn.commit()
        print(f" Importation réussi : {nb_lignes} formations ont été importés !")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def importer_semestres():
    print("Import des Semestres")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = "INSERT OR IGNORE INTO SEMESTRE_INSTANCE(id_formsemestre, id_formation, numero_semestre, annee_scolaire, modalite, date) VALUES (?, ?, ?, ?, ?, ?)"

        liste_fichiers = os.listdir(DOSSIER_DATA)
        nb_lignes = 0

        for nom_fichier in liste_fichiers:

            if nom_fichier.startswith("formsemestres"):

                chemin_complet = os.path.join(DOSSIER_DATA, nom_fichier)

                with open(chemin_complet, 'r', encoding='utf-8') as f:
                    data_json = json.load(f)

                for semestre in data_json :
                    valeurs = (
                        semestre['id'],
                        semestre['formation_id'],
                        semestre['semestre_id'],
                        semestre['annee_scolaire'],
                        semestre['modalite'],
                        semestre['date_debut']
                    )

                    cursor.execute(sql,valeurs)
                    nb_lignes += 1

        conn.commit()
        print(f" Importation réussi : {nb_lignes} semestres ont été importés !")

        cursor.close()
        conn.close()

    except Exception as e:
       print(f"Une erreur est survenue : {e}")

def importer_etudiants():
    print("Import des Etudiants")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = "INSERT OR IGNORE INTO ETUDIANT (id_etudiant, code_nip, code_ine) VALUES (?, ?, ?)"

        liste_fichiers = os.listdir(DOSSIER_DATA)
        nb_lignes = 0

        for nom_fichier in liste_fichiers:

            if nom_fichier.startswith("decisions_jury"):

                chemin_complet = os.path.join(DOSSIER_DATA, nom_fichier)

                with open(chemin_complet, 'r', encoding='utf-8') as f:
                    data_json = json.load(f)

                for etudiant in data_json:

                    valeurs = (
                        etudiant['etudid'],
                        etudiant['code_nip'],
                        etudiant['code_ine']
                    )

                    cursor.execute(sql, valeurs)
                    nb_lignes += 1

        conn.commit()
        print(f" Importation réussi : {nb_lignes} étudiants ont été importés !")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def importer_parcours():
    print("Import des Parcours")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = """INSERT OR IGNORE INTO PARCOURS (id_etudiant, id_formsemestre, decision_annee, decision_semestre, etat_inscription)
                 VALUES (?, ?, ?, ?, ?)"""

        liste_fichiers = os.listdir(DOSSIER_DATA)
        nb_lignes = 0

        for nom_fichier in liste_fichiers:
            if nom_fichier.startswith("decisions_jury"):

                id = re.search(r"_fs_(\d+)_", nom_fichier)
                if id:
                    id_semestre = id.group(1)
                else:
                    continue

                chemin_complet = os.path.join(DOSSIER_DATA, nom_fichier)
                with open(chemin_complet, 'r', encoding='utf-8') as f:
                    data_json = json.load(f)

                for etud in data_json:
                    valeurs = (
                        etud['etudid'],
                        id_semestre,
                        etud['annee'].get('code') if etud['annee'] else None,
                        etud['semestre'].get('code') if etud['semestre'] else None,
                        etud['etat']
                    )

                    cursor.execute(sql, valeurs)
                    nb_lignes += 1

        conn.commit()
        print(f"Importation réussie : {nb_lignes} parcours créés.")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

if __name__ == "__main__":

    print("=" * 70)
    print(" SCRIPT OBSOLÈTE : utilisez désormais  ->  python import_mnemosyne.py")
    print(" (ce script reconstruit l'ancien modèle S3 et n'est plus maintenu)")
    print("=" * 70)
    import sys
    sys.exit(0)

    print("DEMARRAGE DE L'IMPORTATION ")

    try:

        initialiser_bdd()

        importer_departements()
        importer_formations()
        importer_semestres()
        importer_etudiants()
        importer_parcours()
        print("TOUT A ETE IMPORTE AVEC SUCCES DANS 'mnemosyne.db' !")

    except Exception as e:
        print(f"\n Le programme s'est arrêté à cause d'une erreur : {e}")
