import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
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
CLUB_CIBLE = "A.S. Hainneville Escrime"

# Identifiants Email
EMAIL_EXPEDITEUR = "louisecourtoislegal@gmail.com"
MOT_DE_PASSE_APP = os.environ.get("MOT_DE_PASSE_APP") # ⚠️ Pensez à le changer
EMAIL_DESTINATAIRE = "louisecourtoislegal@gmail.com"

def recuperer_engages():
    print(f"Recherche programmée du {DATE_DEBUT} au {DATE_FIN}")
    
    options = webdriver.FirefoxOptions()
    options.add_argument('--headless')
    options.add_argument('--window-size=1920,1080')
    driver = webdriver.Firefox(options=options)
    
    try:
        driver.get(URL_FFE)
        
        # --- 1. REMPLISSAGE DES DATES ---
        """ Décommentez et adaptez cette partie une fois les ID trouvés (Touche F12) :"""
        champ_debut = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "date"))
        )
        champ_fin = driver.find_element(By.NAME, "final-date")

        bouton_recherche = driver.find_element(By.CSS_SELECTOR, ".form__btn-submit")
        
        driver.execute_script("arguments[0].value = arguments[1];", champ_debut, DATE_DEBUT)
        driver.execute_script("arguments[0].value = arguments[1];", champ_fin, DATE_FIN)
        driver.execute_script("arguments[0].click();", bouton_recherche)
        
        
       # --- 2. EXTRACTION DU TITRE ET DU TABLEAU ---
        # On force le bot à attendre 3 secondes le temps que la page charge les résultats
        time.sleep(3) 
        
        titre_element = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "a[href^='/competition/']"))
        )
        nom_competition = titre_element.text

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".section__table"))
        )
        
        lignes = driver.find_elements(By.CSS_SELECTOR, ".section__table-row")
        
        liste_escrimeurs = []
        for ligne in lignes:
            # innerText est beaucoup plus puissant et lit à travers les balises <li>
            texte_ligne = ligne.get_attribute("innerText")
            
            if CLUB_CIBLE.upper() in texte_ligne.upper():
                # Petit bonus : on remplace les sauts de ligne des <li> par des " | " 
                # pour que l'email soit beaucoup plus lisible !
                texte_propre = " | ".join([info.strip() for info in texte_ligne.split('\n') if info.strip()])
                liste_escrimeurs.append(texte_propre)
            
        if not liste_escrimeurs:
            return f"Aucun escrimeur trouvé pour {CLUB_CIBLE} du {DATE_DEBUT} au {DATE_FIN}."
            
        # C. Formatage du mail
        texte_mail = f"🏆 Compétition : {nom_competition}\n"
        texte_mail += f"📅 Semaine du {DATE_DEBUT} au {DATE_FIN}\n"
        texte_mail += f"🏢 Club : {CLUB_CIBLE}\n"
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
        print("Email envoyé avec succès !")
    except Exception as e:
        print(f"Erreur lors de l'envoi de l'email : {e}")

if __name__ == "__main__":
    print("Démarrage du scraping...")
    donnees = recuperer_engages()
    print("Envoi de l'email...")
    envoyer_email(donnees)
