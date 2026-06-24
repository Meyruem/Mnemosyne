import sqlite3
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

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

    ligne = cursor.execute("SELECT type FROM sqlite_master WHERE name = 'PARCOURS'").fetchone()
    if ligne:
        cursor.execute(f"DROP {ligne[0].upper()} IF EXISTS PARCOURS")

    script_creation = """
    -- On supprime les tables métier pour repartir propre (l'ordre respecte les clés)
    DROP TABLE IF EXISTS EVALUER;
    DROP TABLE IF EXISTS INSCRIPTION;
    DROP TABLE IF EXISTS COMPETENCE;
    DROP TABLE IF EXISTS RYTHME;
    DROP TABLE IF EXISTS DECISION;
    DROP TABLE IF EXISTS ETAT;
    DROP TABLE IF EXISTS SEMESTRE_INSTANCE;
    DROP TABLE IF EXISTS FORMATION;
    DROP TABLE IF EXISTS DEPARTEMENT;
    DROP TABLE IF EXISTS ETUDIANT;
    DROP TABLE IF EXISTS scenarios;  -- ancienne table doublon vide (nettoyage)

    CREATE TABLE DEPARTEMENT (
        id_departement INTEGER PRIMARY KEY,
        acronyme TEXT NOT NULL
    );

    CREATE TABLE FORMATION (
        id_formation INTEGER PRIMARY KEY,
        id_departement INTEGER NOT NULL,
        acronyme TEXT,
        titre TEXT,
        annee_but INTEGER,                       -- BUT1/2/3 si identifiable, sinon NULL
        FOREIGN KEY (id_departement) REFERENCES DEPARTEMENT(id_departement),
        CHECK (annee_but IS NULL OR annee_but IN (1, 2, 3))
    );

    CREATE TABLE SEMESTRE_INSTANCE (
        id_formsemestre INTEGER PRIMARY KEY,
        id_formation INTEGER NOT NULL,
        numero_semestre INTEGER NOT NULL,
        annee_scolaire INTEGER NOT NULL,
        date TEXT,
        FOREIGN KEY (id_formation) REFERENCES FORMATION(id_formation),
        CHECK (numero_semestre IN (-1, 1, 2, 3, 4, 5, 6))
    );

    CREATE TABLE ETUDIANT (
        id_etudiant INTEGER PRIMARY KEY AUTOINCREMENT,
        etudid_scodoc TEXT UNIQUE NOT NULL,      -- identifiant interne ScoDoc
        code_nip TEXT,
        code_ine TEXT
    );

    -- Référentiels (tables de codes) : intégrité référentielle + lisibilité
    CREATE TABLE DECISION (
        id_decision INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        libelle TEXT
    );

    CREATE TABLE ETAT (
        id_etat INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        libelle TEXT
    );

    CREATE TABLE RYTHME (
        id_rythme INTEGER PRIMARY KEY AUTOINCREMENT,
        acronyme TEXT UNIQUE NOT NULL,
        nom TEXT
    );

    CREATE TABLE COMPETENCE (
        id_competence INTEGER PRIMARY KEY AUTOINCREMENT,
        code_orebut TEXT UNIQUE,
        nom TEXT NOT NULL,
        acronyme TEXT
    );

    -- INSCRIPTION : entité centrale (ex-association « Suit » réifiée)
    CREATE TABLE INSCRIPTION (
        id_inscription INTEGER PRIMARY KEY AUTOINCREMENT,
        id_etudiant INTEGER NOT NULL,
        id_formsemestre INTEGER NOT NULL,
        annee_universitaire TEXT,
        id_decision INTEGER,                     -- décision annuelle
        id_decision_sem INTEGER,                 -- décision semestrielle
        id_etat INTEGER,
        id_rythme INTEGER,
        UNIQUE (id_etudiant, id_formsemestre),
        FOREIGN KEY (id_etudiant)     REFERENCES ETUDIANT(id_etudiant),
        FOREIGN KEY (id_formsemestre) REFERENCES SEMESTRE_INSTANCE(id_formsemestre),
        FOREIGN KEY (id_decision)     REFERENCES DECISION(id_decision),
        FOREIGN KEY (id_decision_sem) REFERENCES DECISION(id_decision),
        FOREIGN KEY (id_etat)         REFERENCES ETAT(id_etat),
        FOREIGN KEY (id_rythme)       REFERENCES RYTHME(id_rythme)
    );

    -- EVALUER : association porteuse (moyenne par compétence et par inscription)
    CREATE TABLE EVALUER (
        id_inscription INTEGER NOT NULL,
        id_competence INTEGER NOT NULL,
        moyenne REAL,
        PRIMARY KEY (id_inscription, id_competence),
        FOREIGN KEY (id_inscription) REFERENCES INSCRIPTION(id_inscription),
        FOREIGN KEY (id_competence)  REFERENCES COMPETENCE(id_competence)
    );

    -- Tables applicatives : on les garde si elles existent déjà (auth + scénarios)
    CREATE TABLE IF NOT EXISTS scenario (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        formation TEXT NOT NULL,
        annee TEXT NOT NULL,
        niveau_source TEXT NOT NULL,
        destination TEXT NOT NULL,
        decision TEXT NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS utilisateur (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'admin',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    -- Amorces des référentiels (libellés lisibles), rejouables sans doublon
    INSERT OR IGNORE INTO DECISION (code, libelle) VALUES
        ('ADM','Admis'), ('ADSUP','Admission supérieure'), ('ADJ','Admis par le jury'),
        ('ADJR','Admis par le jury (réserve)'), ('PASD','Passage avec dette'),
        ('PAS1NCI','Passage, 1 niveau de compétence insuffisant'), ('RED','Redoublement'),
        ('NAR','Non admis, réorientation'), ('ABAN','Abandon'), ('ABL','Abandon'),
        ('DEM','Démission'), ('DEF','Défaillant'), ('AJ','Ajourné'), ('CMP','Compensé'),
        ('ATT','En attente'), ('ATJ','En attente (jury)'), ('ATB','En attente (bloc)'),
        ('RAT','Rattrapage');

    INSERT OR IGNORE INTO ETAT (code, libelle) VALUES
        ('I','Inscrit'), ('D','Démissionnaire'), ('DEF','Défaillant');

    INSERT OR IGNORE INTO RYTHME (acronyme, nom) VALUES
        ('FI','Formation Initiale'), ('FAP','Formation en Apprentissage (FA)'),
        ('FC','Formation Continue'), ('CPRO','Contrat de Professionnalisation'),
        ('EXT','Formation Externe'), ('LIC','Licence / Autre'), ('OTHER','Autre');

    -- VUE de compatibilité : l'application interroge toujours « PARCOURS »
    DROP VIEW IF EXISTS PARCOURS;
    CREATE VIEW PARCOURS AS
    SELECT  et.etudid_scodoc AS id_etudiant,
            i.id_formsemestre AS id_formsemestre,
            da.code AS decision_annee,
            ds.code AS decision_semestre,
            st.code AS etat_inscription
    FROM      INSCRIPTION i
    JOIN      ETUDIANT et ON et.id_etudiant = i.id_etudiant
    LEFT JOIN DECISION da ON da.id_decision = i.id_decision
    LEFT JOIN DECISION ds ON ds.id_decision = i.id_decision_sem
    LEFT JOIN ETAT     st ON st.id_etat     = i.id_etat;

    -- Index sur les clés étrangères (jointures du diagramme de Sankey)
    CREATE INDEX IF NOT EXISTS idx_formation_dept       ON FORMATION(id_departement);
    CREATE INDEX IF NOT EXISTS idx_semestre_formation   ON SEMESTRE_INSTANCE(id_formation);
    CREATE INDEX IF NOT EXISTS idx_inscription_etudiant ON INSCRIPTION(id_etudiant);
    CREATE INDEX IF NOT EXISTS idx_inscription_semestre ON INSCRIPTION(id_formsemestre);
    """
    cursor.executescript(script_creation)
    conn.commit()

    conn.close()
    print("Insert fait ! (schéma normalisé créé)")

def est_un_but(formation):

    acronyme = (formation.get('acronyme') or '').upper()
    titre = (formation.get('titre') or '').upper()
    return 'BUT' in acronyme or 'BUT' in titre or 'BACHELOR UNIVERSITAIRE' in titre

def annee_but_depuis(formation):

    texte = f"{formation.get('acronyme') or ''} {formation.get('titre') or ''}"
    trouve = re.search(r"BUT\s*-?\s*([123])\b", texte, re.IGNORECASE)
    return int(trouve.group(1)) if trouve else None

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

        sql = "INSERT OR IGNORE INTO FORMATION (id_formation, id_departement, acronyme, titre, annee_but) VALUES (?, ?, ?, ?, ?)"

        nb_lignes = 0
        for formation in data_json:

            if est_un_but(formation):

                valeurs = (
                    formation['id'],
                    formation['dept_id'],
                    formation.get('acronyme'),
                    formation.get('titre'),
                    annee_but_depuis(formation)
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

        formations_but = {ligne[0] for ligne in cursor.execute("SELECT id_formation FROM FORMATION").fetchall()}

        sql = "INSERT OR IGNORE INTO SEMESTRE_INSTANCE(id_formsemestre, id_formation, numero_semestre, annee_scolaire, date) VALUES (?, ?, ?, ?, ?)"

        liste_fichiers = os.listdir(DOSSIER_DATA)
        nb_lignes = 0

        for nom_fichier in liste_fichiers:

            if nom_fichier.startswith("formsemestres"):

                chemin_complet = os.path.join(DOSSIER_DATA, nom_fichier)

                with open(chemin_complet, 'r', encoding='utf-8') as f:
                    data_json = json.load(f)

                for semestre in data_json:

                    if semestre.get('formation_id') not in formations_but:
                        continue
                    valeurs = (
                        semestre['id'],
                        semestre['formation_id'],
                        semestre['semestre_id'],
                        semestre['annee_scolaire'],
                        semestre.get('date_debut')
                    )

                    cursor.execute(sql, valeurs)
                    nb_lignes += 1

        conn.commit()
        print(f" Importation réussi : {nb_lignes} semestres ont été importés !")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def lire_competences(referentiel):

    if isinstance(referentiel, dict):
        comps = referentiel.get('competences', {})
        if isinstance(comps, dict):
            return comps
        if isinstance(comps, list):
            return {c.get('titre', f"c{i}"): c for i, c in enumerate(comps) if isinstance(c, dict)}
    if isinstance(referentiel, list):
        return {c.get('titre', f"c{i}"): c for i, c in enumerate(referentiel) if isinstance(c, dict)}
    return {}

def importer_competences():
    print("Import des Compétences")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = "INSERT OR IGNORE INTO COMPETENCE (code_orebut, nom, acronyme) VALUES (?, ?, ?)"

        liste_fichiers = os.listdir(DOSSIER_DATA)
        nb_lignes = 0

        for nom_fichier in liste_fichiers:

            if nom_fichier.startswith("referentiel_competences_BUT_"):

                chemin_complet = os.path.join(DOSSIER_DATA, nom_fichier)
                with open(chemin_complet, 'r', encoding='utf-8') as f:
                    data_json = json.load(f)

                for nom, comp in lire_competences(data_json).items():
                    titre = comp.get('titre') or nom
                    valeurs = (
                        comp.get('id_orebut'),
                        titre,
                        comp.get('couleur') or (titre[:4].upper() if titre else None)
                    )
                    cursor.execute(sql, valeurs)
                    nb_lignes += 1

        conn.commit()

        nb_distinct = cursor.execute("SELECT COUNT(*) FROM COMPETENCE").fetchone()[0]
        print(f" Importation réussi : {nb_distinct} compétences distinctes ont été importées !")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def importer_etudiants():
    print("Import des Etudiants")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = "INSERT OR IGNORE INTO ETUDIANT (etudid_scodoc, code_nip, code_ine) VALUES (?, ?, ?)"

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
                        etudiant.get('code_nip'),
                        etudiant.get('code_ine')
                    )

                    cursor.execute(sql, valeurs)
                    nb_lignes += 1

        conn.commit()
        print(f" Importation réussi : {nb_lignes} étudiants ont été lus !")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def construire_index_semestres():

    index = {}
    for nom_fichier in os.listdir(DOSSIER_DATA):
        if nom_fichier.startswith("formsemestres"):
            with open(os.path.join(DOSSIER_DATA, nom_fichier), 'r', encoding='utf-8') as f:
                for semestre in json.load(f):
                    index[semestre['id']] = {
                        'modalite': semestre.get('modalite'),
                        'formation_id': semestre.get('formation_id'),
                        'numero_semestre': semestre.get('semestre_id')
                    }
    return index

def construire_competences_par_formation():

    par_formation = {}
    for nom_fichier in os.listdir(DOSSIER_DATA):
        trouve = re.match(r"referentiel_competences_BUT_(\d+)\.json", nom_fichier)
        if not trouve:
            continue
        id_formation = int(trouve.group(1))
        with open(os.path.join(DOSSIER_DATA, nom_fichier), 'r', encoding='utf-8') as f:
            referentiel = json.load(f)
        liste = []
        for nom, comp in lire_competences(referentiel).items():
            liste.append({
                'orebut': comp.get('id_orebut'),
                'numero': comp.get('numero', 0),
                'titre': comp.get('titre') or nom,
                'niveaux': list((comp.get('niveaux') or {}).keys())
            })

        liste.sort(key=lambda c: (c['numero'], c['titre']))
        if liste:
            par_formation[id_formation] = liste
    return par_formation

def importer_inscriptions():
    print("Import des Inscriptions (+ évaluations)")
    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        index_semestres = construire_index_semestres()
        competences_par_formation = construire_competences_par_formation()

        def id_decision(code):
            if not code:
                return None
            cursor.execute("INSERT OR IGNORE INTO DECISION (code, libelle) VALUES (?, ?)", (code, code))
            r = cursor.execute("SELECT id_decision FROM DECISION WHERE code = ?", (code,)).fetchone()
            return r[0] if r else None

        def id_etat(code):
            if not code:
                return None
            cursor.execute("INSERT OR IGNORE INTO ETAT (code, libelle) VALUES (?, ?)", (code, code))
            r = cursor.execute("SELECT id_etat FROM ETAT WHERE code = ?", (code,)).fetchone()
            return r[0] if r else None

        def id_rythme(modalite):
            if not modalite:
                return None
            cursor.execute("INSERT OR IGNORE INTO RYTHME (acronyme, nom) VALUES (?, ?)", (modalite, modalite))
            r = cursor.execute("SELECT id_rythme FROM RYTHME WHERE acronyme = ?", (modalite,)).fetchone()
            return r[0] if r else None

        def annee_but_du_semestre(numero):
            if numero in (1, 2):
                return 'BUT1'
            if numero in (3, 4):
                return 'BUT2'
            if numero in (5, 6):
                return 'BUT3'
            return None

        sql_inscription = """INSERT OR IGNORE INTO INSCRIPTION
            (id_etudiant, id_formsemestre, annee_universitaire, id_decision, id_decision_sem, id_etat, id_rythme)
            VALUES (?, ?, ?, ?, ?, ?, ?)"""
        sql_evaluer = "INSERT OR IGNORE INTO EVALUER (id_inscription, id_competence, moyenne) VALUES (?, ?, ?)"

        liste_fichiers = os.listdir(DOSSIER_DATA)
        nb_inscriptions = 0
        nb_evaluations = 0

        for nom_fichier in liste_fichiers:
            if nom_fichier.startswith("decisions_jury"):

                trouve = re.search(r"_fs_(\d+)_", nom_fichier)
                if not trouve:
                    continue
                id_semestre = int(trouve.group(1))

                meta = index_semestres.get(id_semestre)
                if meta is None:
                    continue
                rythme = id_rythme(meta['modalite'])
                annee_but = annee_but_du_semestre(meta['numero_semestre'])
                competences = competences_par_formation.get(meta['formation_id'])

                chemin_complet = os.path.join(DOSSIER_DATA, nom_fichier)
                with open(chemin_complet, 'r', encoding='utf-8') as f:
                    data_json = json.load(f)

                for etud in data_json:
                    etudid = etud.get('etudid')
                    if not etudid:
                        continue

                    r = cursor.execute("SELECT id_etudiant FROM ETUDIANT WHERE etudid_scodoc = ?", (etudid,)).fetchone()
                    if r is None:
                        continue
                    cle_etudiant = r[0]

                    annee_obj = etud.get('annee') or {}
                    dec_annee = annee_obj.get('code') if isinstance(annee_obj, dict) else None
                    annee_scolaire = annee_obj.get('annee_scolaire') if isinstance(annee_obj, dict) else None
                    sem_obj = etud.get('semestre')
                    if isinstance(sem_obj, dict):
                        dec_semestre = sem_obj.get('code')
                    elif isinstance(sem_obj, list) and sem_obj and isinstance(sem_obj[0], dict):
                        dec_semestre = sem_obj[0].get('code')
                    else:
                        dec_semestre = None
                    annee_univ = f"{annee_scolaire}/{annee_scolaire + 1}" if annee_scolaire else None

                    valeurs = (
                        cle_etudiant,
                        id_semestre,
                        annee_univ,
                        id_decision(dec_annee),
                        id_decision(dec_semestre),
                        id_etat(etud.get('etat')),
                        rythme
                    )
                    cursor.execute(sql_inscription, valeurs)
                    nb_inscriptions += 1

                    r = cursor.execute(
                        "SELECT id_inscription FROM INSCRIPTION WHERE id_etudiant = ? AND id_formsemestre = ?",
                        (cle_etudiant, id_semestre)).fetchone()
                    id_inscription = r[0]

                    rcues = etud.get('rcues') or []
                    if rcues and competences and annee_but:
                        comps_annee = [c for c in competences if annee_but in c['niveaux']]
                        nb = min(len(comps_annee), len(rcues))
                        for i in range(nb):

                            rc = cursor.execute("SELECT id_competence FROM COMPETENCE WHERE code_orebut = ?",
                                                (comps_annee[i]['orebut'],)).fetchone()
                            if rc:
                                cursor.execute(sql_evaluer, (id_inscription, rc[0], rcues[i].get('moy')))
                                nb_evaluations += 1

        conn.commit()
        print(f"Importation réussie : {nb_inscriptions} inscriptions et {nb_evaluations} évaluations créées.")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def assurer_admin():

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        nb = cursor.execute("SELECT COUNT(*) FROM utilisateur").fetchone()[0]
        if nb == 0:
            try:
                import bcrypt
                mot_de_passe = bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
            except Exception:
                mot_de_passe = "admin123"
            cursor.execute("INSERT INTO utilisateur (username, password, role) VALUES (?, ?, 'admin')",
                           ("admin", mot_de_passe))
            conn.commit()
            print(" Compte administrateur par défaut créé : admin / admin123")
        else:
            print(f" {nb} compte(s) utilisateur conservé(s)")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Une erreur est survenue : {e}")

def run_import():

    initialiser_bdd()
    importer_departements()
    importer_formations()
    importer_semestres()
    importer_competences()
    importer_etudiants()
    importer_inscriptions()
    assurer_admin()

if __name__ == "__main__":
    print("DEMARRAGE DE L'IMPORTATION ")

    try:

        initialiser_bdd()

        importer_departements()
        importer_formations()
        importer_semestres()
        importer_competences()
        importer_etudiants()
        importer_inscriptions()
        assurer_admin()
        print("TOUT A ETE IMPORTE AVEC SUCCES DANS 'mnemosyne.db' !")

    except Exception as e:
        print(f"\n Le programme s'est arrêté à cause d'une erreur : {e}")
