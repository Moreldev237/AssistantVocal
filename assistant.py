import tkinter as tk
from tkinter import ttk, messagebox
import speech_recognition as sr
import pyttsx3
import requests
import threading
import time
import pygame
import json
import pandas as pd
import os
from datetime import datetime
import random

class AssistantMeteoAvecDataset:
    def __init__(self, root):
        self.root = root
        self.root.title("Assistant Vocal Météo avec Dataset")
        self.root.geometry("700x550")
        self.root.configure(bg='#2C3E50')
        
        # Initialisation des composants audio
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.tts_engine = pyttsx3.init()
        
        # Chargement du dataset
        self.dataset_meteo = self.charger_dataset()
        self.reponses_predefinies = self.charger_reponses()
        
        # Configuration de la voix française
        self.configurer_voix_francaise()
        
        # Initialisation de pygame
        pygame.mixer.init()
        
        # Variables d'état
        self.en_ecoute = False
        self.thread_ecoute = None
        
        # Création de l'interface
        self.creer_interface()
        
        # Calibration du microphone
        self.calibrer_microphone()
        
    def charger_dataset(self):
        """Charge le dataset météo depuis différents formats"""
        dataset = None
        
        try:
            # Essayer de charger depuis CSV
            if os.path.exists("data/meteo_dataset.csv"):
                dataset = pd.read_csv("data/meteo_dataset.csv")
                print("Dataset CSV chargé avec succès")
            
            # Essayer de charger depuis JSON
            elif os.path.exists("data/meteo_dataset.json"):
                with open("data/meteo_dataset.json", 'r', encoding='utf-8') as f:
                    data_json = json.load(f)
                dataset = pd.DataFrame(data_json)
                print("Dataset JSON chargé avec succès")
            
            else:
                # Dataset par défaut intégré au code
                print("Chargement du dataset intégré")
                data_par_defaut = {
                    'region': ['Paris', 'Lyon', 'Marseille', 'Bordeaux', 'Lille', 'Toulouse', 'Nice', 'Strasbourg'],
                    'temperature': [15, 18, 22, 17, 13, 20, 21, 16],
                    'description': ['ciel dégagé', 'partiellement nuageux', 'ensoleillé', 'pluvieux', 'nuageux', 'ensoleillé', 'ciel dégagé', 'brumeux'],
                    'humidite': [65, 70, 60, 80, 75, 55, 58, 85],
                    'vent': [12, 10, 15, 20, 18, 12, 14, 8]
                }
                dataset = pd.DataFrame(data_par_defaut)
                
        except Exception as e:
            print(f"Erreur lors du chargement du dataset: {e}")
            # Dataset de secours
            data_secours = {
                'region': ['Paris', 'Lyon', 'Marseille'],
                'temperature': [15, 18, 22],
                'description': ['ciel dégagé', 'partiellement nuageux', 'ensoleillé'],
                'humidite': [65, 70, 60],
                'vent': [12, 10, 15]
            }
            dataset = pd.DataFrame(data_secours)
        
        return dataset
    
    def charger_reponses(self):
        """Charge les réponses prédéfinies depuis un fichier JSON"""
        reponses = {
            "accueil": [
                "Bonjour ! Je suis votre assistant météo. Demandez-moi le temps qu'il fait dans une région.",
                "Salut ! Je peux vous donner la météo des principales villes françaises.",
                "Hello ! Dites-moi une ville et je vous donne sa météo."
            ],
            "incompris": [
                "Je n'ai pas compris. Pouvez-vous répéter ?",
                "Désolé, je n'ai pas saisi. De quelle région voulez-vous la météo ?",
                "Pouvez-vous reformuler votre demande ?"
            ],
            "non_trouve": [
                "Je ne trouve pas cette région dans ma base de données.",
                "Désolé, je n'ai pas d'information météo pour cette ville.",
                "Cette région n'est pas dans mon dataset actuel."
            ],
            "erreur": [
                "Désolé, une erreur s'est produite.",
                "Je rencontre un problème technique.",
                "Veuillez réessayer dans quelques instants."
            ]
        }
        
        try:
            if os.path.exists("data/reponses_meteo.json"):
                with open("data/reponses_meteo.json", 'r', encoding='utf-8') as f:
                    reponses_chargees = json.load(f)
                reponses.update(reponses_chargees)
        except Exception as e:
            print(f"Erreur lors du chargement des réponses: {e}")
        
        return reponses
    
    def configurer_voix_francaise(self):
        """Configure une voix française si disponible"""
        voices = self.tts_engine.getProperty('voices')
        for voice in voices:
            if 'french' in voice.name.lower() or 'français' in voice.name.lower():
                self.tts_engine.setProperty('voice', voice.id)
                break
        self.tts_engine.setProperty('rate', 150)
        self.tts_engine.setProperty('volume', 0.8)

    def calibrer_microphone(self):
        """Calibre le microphone pour réduire le bruit ambiant"""
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            
    def creer_interface(self):
        """Crée l'interface graphique"""
        # Titre
        titre = tk.Label(self.root, text="Assistant Vocal Météo avec Dataset", 
                        font=('Arial', 18, 'bold'), 
                        fg='white', bg='#2C3E50')
        titre.pack(pady=15)
        
        # Cadre principal
        cadre_principal = tk.Frame(self.root, bg='#34495E', padx=20, pady=20)
        cadre_principal.pack(pady=10, padx=20, fill='both', expand=True)
        
        # Instructions
        instructions = tk.Label(cadre_principal, 
                               text="Appuyez sur le bouton et demandez la météo d'une région de notre dataset",
                               font=('Arial', 12), 
                               fg='white', bg='#34495E', wraplength=500)
        instructions.pack(pady=10)
        
        # Bouton d'écoute
        self.bouton_ecoute = tk.Button(cadre_principal, 
                                      text="🎤 Parler", 
                                      font=('Arial', 16, 'bold'),
                                      command=self.basculer_ecoute,
                                      bg='#E74C3C', 
                                      fg='white',
                                      width=20,
                                      height=2)
        self.bouton_ecoute.pack(pady=15)
        
        # Indicateur d'état
        self.indicateur_etat = tk.Label(cadre_principal, 
                                       text="Prêt à écouter",
                                       font=('Arial', 12), 
                                       fg='#2ECC71', bg='#34495E')
        self.indicateur_etat.pack(pady=5)
        
        # Info dataset
        info_dataset = tk.Label(cadre_principal, 
                               text=f"Dataset chargé: {len(self.dataset_meteo)} régions disponibles",
                               font=('Arial', 10), 
                               fg='#AED6F1', bg='#34495E')
        info_dataset.pack(pady=5)
        
        # Zone de texte pour afficher la conversation
        cadre_texte = tk.Frame(cadre_principal, bg='#2C3E50')
        cadre_texte.pack(fill='both', expand=True, pady=10)
        
        self.texte_conversation = tk.Text(cadre_texte, 
                                         height=12,
                                         font=('Arial', 10),
                                         bg='#1C2833',
                                         fg='white',
                                         wrap=tk.WORD,
                                         state=tk.DISABLED)
        scrollbar = tk.Scrollbar(cadre_texte, command=self.texte_conversation.yview)
        self.texte_conversation.configure(yscrollcommand=scrollbar.set)
        
        self.texte_conversation.pack(side=tk.LEFT, fill='both', expand=True)
        scrollbar.pack(side=tk.RIGHT, fill='y')
        
        # Bouton pour afficher le dataset
        bouton_dataset = tk.Button(cadre_principal, 
                                  text="📊 Afficher le Dataset",
                                  font=('Arial', 10),
                                  command=self.afficher_dataset,
                                  bg='#3498DB', 
                                  fg='white')
        bouton_dataset.pack(pady=5)

    def afficher_dataset(self):
        """Affiche le dataset dans une nouvelle fenêtre"""
        fenetre_dataset = tk.Toplevel(self.root)
        fenetre_dataset.title("Dataset Météo")
        fenetre_dataset.geometry("600x400")
        fenetre_dataset.configure(bg='#2C3E50')
        
        # Titre
        titre = tk.Label(fenetre_dataset, text="Dataset Météo Chargé", 
                        font=('Arial', 16, 'bold'), 
                        fg='white', bg='#2C3E50')
        titre.pack(pady=10)
        
        # Cadre pour le tableau
        cadre_tableau = tk.Frame(fenetre_dataset, bg='#34495E')
        cadre_tableau.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Création du treeview (tableau)
        colonnes = list(self.dataset_meteo.columns)
        tree = ttk.Treeview(cadre_tableau, columns=colonnes, show='headings', height=15)
        
        # Configuration des colonnes
        for col in colonnes:
            tree.heading(col, text=col.capitalize())
            tree.column(col, width=100)
        
        # Ajout des données
        for index, row in self.dataset_meteo.iterrows():
            tree.insert('', tk.END, values=list(row))
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(cadre_tableau, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill='both', expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def ajouter_message(self, message, emetteur="Utilisateur"):
        """Ajoute un message à la zone de conversation"""
        self.texte_conversation.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.texte_conversation.insert(tk.END, f"[{timestamp}] {emetteur}: {message}\n")
        self.texte_conversation.see(tk.END)
        self.texte_conversation.config(state=tk.DISABLED)

    def parler(self, texte):
        """Fonction de synthèse vocale"""
        def parler_thread():
            self.tts_engine.say(texte)
            self.tts_engine.runAndWait()
        
        thread_parole = threading.Thread(target=parler_thread)
        thread_parole.daemon = True
        thread_parole.start()

    def obtenir_meteo_dataset(self, ville):
        """Récupère la météo depuis le dataset"""
        try:
            # Normaliser le nom de la ville
            ville = ville.lower().strip()
            
            # Chercher dans le dataset
            resultat = self.dataset_meteo[self.dataset_meteo['region'].str.lower() == ville]
            
            if not resultat.empty:
                ligne = resultat.iloc[0]
                reponse = (f"À {ligne['region']}, il fait {ligne['temperature']}°C "
                          f"avec {ligne['description']}. "
                          f"Humidité: {ligne['humidite']}%, "
                          f"Vent: {ligne['vent']} km/h")
                return reponse
            else:
                return random.choice(self.reponses_predefinies["non_trouve"])
                
        except Exception as e:
            print(f"Erreur dataset: {e}")
            return random.choice(self.reponses_predefinies["erreur"])

    def traiter_commande_vocale(self, texte):
        """Traite la commande vocale et génère une réponse"""
        texte = texte.lower()
        
        # Liste des régions disponibles dans le dataset
        regions_disponibles = [r.lower() for r in self.dataset_meteo['region'].tolist()]
        
        # Recherche de la région mentionnée
        region_trouvee = None
        for region in regions_disponibles:
            if region in texte:
                region_trouvee = region
                break
        
        if region_trouvee:
            reponse = self.obtenir_meteo_dataset(region_trouvee)
        else:
            # Si aucune région trouvée, donner la liste des régions disponibles
            regions_liste = ", ".join(self.dataset_meteo['region'].tolist())
            reponse = f"Je peux vous donner la météo pour: {regions_liste}. De quelle région voulez-vous connaître la météo ?"
        
        return reponse

    def ecouter_et_traiter(self):
        """Écoute la voix et traite la commande"""
        try:
            self.ajouter_message("Écoute en cours...", "Système")
            self.indicateur_etat.config(text="🎤 Écoute en cours...", fg='#F39C12')
            
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=10, phrase_time_limit=10)
            
            self.indicateur_etat.config(text="🔄 Traitement...", fg='#3498DB')
            
            # Reconnaissance vocale
            texte = self.recognizer.recognize_google(audio, language="fr-FR")
            self.ajouter_message(texte, "Vous")
            
            # Traitement de la commande
            reponse = self.traiter_commande_vocale(texte)
            self.ajouter_message(reponse, "Assistant")
            
            # Réponse vocale
            self.parler(reponse)
            
        except sr.WaitTimeoutError:
            message_erreur = "Délai d'écoute dépassé"
            self.ajouter_message(message_erreur, "Système")
            self.parler("Je n'ai rien entendu. Pouvez-vous répéter ?")
        except sr.UnknownValueError:
            message_erreur = random.choice(self.reponses_predefinies["incompris"])
            self.ajouter_message("Commande non comprise", "Système")
            self.parler(message_erreur)
        except Exception as e:
            message_erreur = f"Erreur: {str(e)}"
            self.ajouter_message(message_erreur, "Système")
            self.parler(random.choice(self.reponses_predefinies["erreur"]))
        finally:
            self.en_ecoute = False
            self.bouton_ecoute.config(text="🎤 Parler", bg='#E74C3C')
            self.indicateur_etat.config(text="Prêt à écouter", fg='#2ECC71')

    def basculer_ecoute(self):
        """Active ou désactive l'écoute vocale"""
        if not self.en_ecoute:
            self.en_ecoute = True
            self.bouton_ecoute.config(text="⏹️ Arrêter", bg='#95A5A6')
            self.thread_ecoute = threading.Thread(target=self.ecouter_et_traiter)
            self.thread_ecoute.daemon = True
            self.thread_ecoute.start()
        else:
            self.en_ecoute = False
            self.bouton_ecoute.config(text="🎤 Parler", bg='#E74C3C')
            self.indicateur_etat.config(text="Prêt à écouter", fg='#2ECC71')

def main():
    root = tk.Tk()
    app = AssistantMeteoAvecDataset(root)
    root.mainloop()

if __name__ == "__main__":
    main()