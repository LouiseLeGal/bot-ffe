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
        driver.get(URL_FFE)
        
        # --- 1. REMPLISSAGE DES DATES (MÉTHODE BULLDOZER) ---
        champ_debut = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "date"))
        )
        champ_fin = driver.find_element(By.NAME, "final-date")
        bouton_recherche = driver.find_element(By.CSS_SELECTOR, ".form__btn-submit")
        
        # Destruction des bandeaux
        driver.execute_script("""
            var bloqueurs = document.querySelectorAll('header, #tarteaucitronRoot, .cookie-banner, .navbar');
            bloqueurs.forEach(b => b.remove());
        """)
        
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", champ_debut)
        time.sleep(1)
        
        champ_debut.clear()
        champ_debut.send_keys(DATE_DEBUT + '\t')
        champ_fin.clear()
        champ_fin.send_keys(DATE_FIN + '\t')
        
        time.sleep(1)
        bouton_recherche.click()
        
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
                
            # C'est ici la magie : on cherche les boutons des catégories !
            elements_categories = driver.find_elements(By.CSS_SELECTOR, "a.tile__btn[href*='/engages/']")
            urls_categories = []
            for btn in elements_categories:
                url_cat = btn.get_attribute("href")
                if url_cat and url_cat not in urls_categories:
                    urls_categories.append(url_cat)
                    
            print(f"   -> {len(urls_categories)} catégories/armes trouvées.", flush=True)
            
            # On visite chaque catégorie pour enfin lire le tableau
            for url_cat in urls_categories:
                driver.get(url_cat)
                time.sleep(2)
                
                try:
                    # On essaie de récupérer le nom de la catégorie (ex: Epée Senior Dame)
                    nom_categorie = driver.find_element(By.CSS_SELECTOR, "h2").text
                except:
                    nom_categorie = ""
                    
                lignes = driver.find_elements(By.CSS_SELECTOR, ".section__table-row")
                for ligne in lignes:
                    texte_ligne = ligne.get_attribute("textContent")
                    
                    if CLUB_CIBLE.upper() in texte_ligne.upper():
                        texte_propre = " | ".join([info.strip() for info in texte_ligne.split('\n') if info.strip()])
                        # On regroupe le nom de la compète ET de la catégorie pour le mail
                        titre_complet = f"🤺 {titre_comp} - {nom_categorie}".strip(" -")
                        liste_escrimeurs.append(f"{titre_complet}\n   {texte_propre}\n")
                    
        if not liste_escrimeurs:
            return f"Aucun escrimeur trouvé pour {CLUB_CIBLE} du {DATE_DEBUT} au {DATE_FIN}."
            
        # --- 4. FORMATAGE DU MAIL ---
        texte_mail = f"📅 Engagements de la semaine du {DATE_DEBUT} au {DATE_FIN}\n"
        texte_mail += f"🏢 Club cherché : {CLUB_CIBLE}\n"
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
