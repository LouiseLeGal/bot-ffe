import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime, timedelta
import time
import os

# --- CALCUL AUTOMATIQUE DES DATES ---
def obtenir_dates_semaine():
    aujourd_hui = datetime.now()
    lundi = aujourd_hui - timedelta(days=aujourd_hui.weekday())
    dimanche = lundi + timedelta(days=6)
    
    date_debut = lundi.strftime("%d/%m/%Y")
    date_fin = dimanche.strftime("%d/%m/%Y")
    return date_debut, date_fin

DATE_DEBUT, DATE_FIN = obtenir_dates_semaine()

# --- CONFIGURATION ---
URL_FFE = "https://www.ffescrime.fr/calendrier/"
CLUB_CIBLE = "HAINNEVILLE"
# NOUVEAU : On définit les armes qui nous intéressent (en majuscules)
ARMES_AUTORISEES = ["FLEURET", "EPEE", "ÉPÉE"] 

# Identifiants Email
EMAIL_EXPEDITEUR = "louisecourtoislegal@gmail.com"
MOT_DE_PASSE_APP = os.environ.get("MOT_DE_PASSE_APP") 
EMAIL_DESTINATAIRE = "louisecourtoislegal@gmail.com"

def recuperer_engages():
    print(f"Recherche programmée du {DATE_DEBUT} au {DATE_FIN}", flush=True)
    
    options = webdriver.FirefoxOptions()
    options.add_argument('--headless')
    options.add_argument('--window-size=1920,1080')
    driver = webdriver.Firefox(options=options)
    
    try:
        # --- 1. ACCÈS DIRECT PAR L'URL (CONTOURNEMENT DU FORMULAIRE) ---
        date_debut_url = DATE_DEBUT.replace("/", "%2F")
        date_fin_url = DATE_FIN.replace("/", "%2F")
        
        url_recherche = f"{URL_FFE}?date={date_debut_url}&final-date={date_fin_url}"
        print(f"Ouverture de l'URL directe : {url_recherche}", flush=True)
        driver.get(url_recherche)
        
        # --- 2. RÉCUPÉRATION DES COMPÉTITIONS ---
        print("Attente du chargement du calendrier (5s)...", flush=True)
        time.sleep(5) 
        
        elements_liens = driver.find_elements(By.CSS_SELECTOR, "a[href^='/competition/']")
        urls_competitions = []
        for element in elements_liens:
            url = element.get_attribute("href")
            if url and url not in urls_competitions:
                urls_competitions.append(url)
                
        print(f"Nombre de compétitions ce week-end : {len(urls_competitions)}", flush=True)
        
        liste_escrimeurs = []
        
        # --- 3. VISITE DE CHAQUE COMPÉTITION ET DE SES CATÉGORIES ---
        for index, url in enumerate(urls_competitions):
            print(f"[{index + 1}/{len(urls_competitions)}] Visite de la compétition...", flush=True)
            driver.get(url) 
            time.sleep(2)   
            
            try:
                titre_comp = driver.find_element(By.CSS_SELECTOR, "h1").text
            except:
                titre_comp = "Compétition"
                
            elements_categories = driver.find_elements(By.CSS_SELECTOR, "a.tile__btn[href*='/engages/']")
            urls_categories = []
            for btn in elements_categories:
                url_cat = btn.get_attribute("href")
                if url_cat and url_cat not in urls_categories:
                    urls_categories.append(url_cat)
            
            for url_cat in urls_categories:
                driver.get(url_cat)
                time.sleep(2)
                
                try:
                    nom_categorie = driver.find_element(By.CSS_SELECTOR, "h2").text
                except:
                    nom_categorie = ""
                    
                # --- NOUVEAU FILTRE D'ARME ---
                # On regroupe le titre de la compétition et de la catégorie pour chercher le nom de l'arme
                texte_titres = (titre_comp + " " + nom_categorie).upper()
                
                # Si AUCUNE des armes autorisées n'est dans le texte, on passe à la catégorie suivante
                if not any(arme in texte_titres for arme in ARMES_AUTORISEES):
                    continue
                # -----------------------------
                
                lignes = driver.find_elements(By.CSS_SELECTOR, ".section__table-row")
                for ligne in lignes:
                    texte_ligne = ligne.get_attribute("textContent")
                    
                    if CLUB_CIBLE.upper() in texte_ligne.upper():
                        texte_propre = " | ".join([info.strip() for info in texte_ligne.split('\n') if info.strip()])
                        titre_complet = f"🤺 {titre_comp} - {nom_categorie}".strip(" -")
                        liste_escrimeurs.append(f"{titre_complet}\n   {texte_propre}\n")
                    
        if not liste_escrimeurs:
            return f"Aucun escrimeur trouvé à l'épée ou au fleuret pour {CLUB_CIBLE} du {DATE_DEBUT} au {DATE_FIN}."
            
        # --- 4. FORMATAGE DU MAIL ---
        texte_mail = f"📅 Engagements de la semaine du {DATE_DEBUT} au {DATE_FIN}\n"
        texte_mail += f"🏢 Club cherché : {CLUB_CIBLE} (Fleuret & Épée uniquement)\n"
        texte_mail += "-" * 40 + "\n\n"
        
        texte_mail += "\n".join(liste_escrimeurs)
        return texte_mail
        
    except Exception as e:
        return f"Erreur lors du scraping de la page : {e}"

    finally:
        driver.quit()

def envoyer_email(contenu):
    msg = MIMEMultipart()
    msg['From'] = EMAIL_EXPEDITEUR
    msg['To'] = EMAIL_DESTINATAIRE
    msg['Subject'] = "🤺 Récapitulatif Hebdomadaire : Engagés FFE"

    msg.attach(MIMEText(contenu, 'plain', 'utf-8'))

    try:
        serveur = smtplib.SMTP('smtp.gmail.com', 587)
        serveur.starttls()
        serveur.login(EMAIL_EXPEDITEUR, MOT_DE_PASSE_APP)
        serveur.send_message(msg)
        serveur.quit()
        print("Email envoyé avec succès !", flush=True)
    except Exception as e:
        print(f"Erreur lors de l'envoi de l'email : {e}", flush=True)

if __name__ == "__main__":
    print("Démarrage du scraping...", flush=True)
    donnees = recuperer_engages()
    print("Envoi de l'email...", flush=True)
    envoyer_email(donnees)
