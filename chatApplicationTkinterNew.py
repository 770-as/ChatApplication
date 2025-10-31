
import tkinter as tk 
from tkinter import messagebox
import socket
import time
import threading

# Configuration for the server connection
HOST = "localhost"
PORT = 1990 # MODIFIÉ: Changement de port pour correspondre au serveur

class App:
    def __init__(self, master):
        self.master = master
        master.title("Real-Time Notes Client")
        master.geometry("400x550")
        master.resizable(True, True) 
        
        # Socket and Threading setup
        self.client_socket = None
        self.receive_thread = None
        self.stop_threads = False

        

        # Connection Status Label
        self.status_var = tk.StringVar(value="Statut: Déconnecté") # Français
        self.status_label = tk.Label(master, textvariable=self.status_var, fg="red", font=("Helvetica", 10, "bold"))
        self.status_label.pack(pady=(10, 5))

        # Chat/Response Log Area
        self.log_label = tk.Label(master, text="Réponses du Serveur/Journal des Notes", font=("Helvetica", 12, "bold")) # Français
        self.log_label.pack(pady=(5, 0))
        self.chat_log = tk.Text(master, height=18, width=45, bd=2, relief=tk.SUNKEN, font=("Consolas", 10), wrap=tk.WORD, state=tk.DISABLED)
        self.chat_log.pack(pady=5, padx=20)
        
        # Input Area
        self.input_label = tk.Label(master, text="Entrez votre message/note à envoyer :", font=("Helvetica", 10)) # Français
        self.input_label.pack(pady=(5, 0))
        self.text_input = tk.Text(master, height=5, width=45, bd=1, relief=tk.RIDGE, font=("Consolas", 10), wrap=tk.WORD)
        self.text_input.pack(pady=5, padx=20)

        # Send Button
        self.submit_button = tk.Button(master, text="Envoyer la Note", command=self.send_message, bg="#4CAF50", fg="white", font=("Helvetica", 10, "bold"), activebackground="#45a049") # Français
        self.submit_button.pack(pady=10)

        # --- Connection Logic ---

        # Start the connection attempt in a separate thread
        self.connect_thread = threading.Thread(target=self.attempt_connection)
        self.connect_thread.daemon = True 
        self.connect_thread.start()

        # Set a protocol for closing the window cleanly
        master.protocol("WM_DELETE_WINDOW", self.on_closing)

    def attempt_connection(self, host=HOST, port=PORT):
        """Attempts to connect to the server repeatedly until successful."""
        while not self.client_socket and not self.stop_threads:
            try:
                # 1. Create a socket
                temp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                # Setting a timeout helps prevent the thread from hanging indefinitely
                temp_socket.settimeout(5) 
                
                # 2. Attempt to connect
                temp_socket.connect((host, port))
                
                # 3. Connection successful
                self.client_socket = temp_socket
                self.client_socket.settimeout(None) # Remove timeout for continuous receive
                
                # Update UI on successful connection
                self.master.after(0, lambda: self.status_var.set("Statut: Connecté")) # Français
                self.master.after(0, lambda: self.status_label.config(fg="green"))
                self.master.after(0, lambda: self.update_chat_log(f"--- Connexion réussie à {host}:{port} ---")) # Français
                print("Client connected successfully.")
                
                # Start the receive thread only after a successful connection
                self.receive_thread = threading.Thread(target=self.receive_messages)
                self.receive_thread.daemon = True
                self.receive_thread.start()
                break

            except ConnectionRefusedError:
                self.master.after(0, lambda: self.status_var.set(f"Statut: Connexion Refusée. Réessai dans 3s...")) # Français
                self.master.after(0, lambda: self.status_label.config(fg="orange")) # Changer en orange pour "Refusé"
                print("Connection refused. Retrying...")
                time.sleep(3)
            except socket.timeout:
                self.master.after(0, lambda: self.status_var.set(f"Statut: Délai dépassé. Réessai dans 3s...")) # Français
                self.master.after(0, lambda: self.status_label.config(fg="orange"))
                print("Connection attempt timed out. Retrying...")
                time.sleep(3)
            except Exception as e:
                # Handle WinError 10049 or other generic errors
                error_msg = str(e)
                self.master.after(0, lambda: self.status_var.set(f"Statut: Erreur - {error_msg.split(':')[0]}. Réessai dans 5s...")) # Français
                self.master.after(0, lambda: self.status_label.config(fg="red"))
                print(f"Connection error: {error_msg}")
                
                # CRUCIAL: Close the socket if it failed to connect completely
                if 'temp_socket' in locals():
                    try:
                        temp_socket.close()
                    except:
                        pass
                time.sleep(5)

    def receive_messages(self):
        """Continuously listens for and processes messages from the server."""
        while not self.stop_threads and self.client_socket:
            try:
                # Receive up to 4096 bytes
                data = self.client_socket.recv(4096)
                if data:
                    message = data.decode("utf-8")
                    # Safely update the chat log on the main thread
                    self.master.after(0, lambda: self.update_chat_log(f"Serveur: {message.strip()}")) # Français
                else:
                    # Server closed the connection gracefully
                    raise ConnectionResetError("Server closed connection.")

            except (ConnectionResetError, BrokenPipeError, OSError):
                # Connection was lost or broken
                self.master.after(0, lambda: self.update_chat_log("--- Connexion perdue. Tentative de reconnexion... ---")) # Français
                self.master.after(0, lambda: self.status_var.set("Statut: Déconnecté. Réessai...")) # Français
                self.master.after(0, lambda: self.status_label.config(fg="red"))
                
                # Clean up the broken socket
                try:
                    self.client_socket.close()
                except:
                    pass
                self.client_socket = None
                
                # Attempt reconnection in the background
                reconnect_thread = threading.Thread(target=self.attempt_connection)
                reconnect_thread.daemon = True
                reconnect_thread.start()
                break # Exit the current receive loop

            except Exception as e:
                print(f"Unexpected error in receive loop: {e}")
                break

    def update_chat_log(self, message):
        """Safely inserts a message into the read-only chat log and scrolls to the end."""
        self.chat_log.config(state=tk.NORMAL)
        self.chat_log.insert(tk.END, message + "\n")
        self.chat_log.see(tk.END) # Auto-scroll to the bottom
        self.chat_log.config(state=tk.DISABLED)

    def send_message(self):
        """Retrieves input and sends it over the socket."""
        # "1.0" specifies line 1, character 0
        # "end-1c" specifies the ending position, minus one character (to exclude the trailing newline)
        raw_content = self.text_input.get("1.0", "end-1c").strip() 

        if not raw_content:
            messagebox.showwarning("Message Vide", "Veuillez entrer un message avant d'envoyer.") # Français
            return

        if not self.client_socket:
            messagebox.showwarning("Non Connecté", "Le client n'est pas connecté au serveur. Veuillez attendre.") # Français
            return

        try:
            data_to_send = raw_content.encode("utf-8")
            self.client_socket.sendall(data_to_send)
            
            # Update log and clear input on successful send
            self.update_chat_log(f"Vous: {raw_content}") # Français
            self.text_input.delete("1.0", "end")
            
        except BrokenPipeError:
            messagebox.showerror("Erreur d'Envoi", "Connexion perdue lors de l'envoi de données. Tentative de reconnexion...") # Français
            # Trigger reconnection logic by setting socket to None
            try:
                self.client_socket.close()
            except:
                pass
            self.client_socket = None
            reconnect_thread = threading.Thread(target=self.attempt_connection)
            reconnect_thread.daemon = True
            reconnect_thread.start()
            
        except Exception as e:
            messagebox.showerror("Erreur Générale d'Envoi", f"Une erreur inattendue s'est produite : {e}") # Français

    def on_closing(self):
        """Handles closing the window and stopping all threads cleanly."""
        if messagebox.askokcancel("Quitter", "Voulez-vous quitter ?"): # Français
            self.stop_threads = True
            
            # Close the socket if it's open
            if self.client_socket:
                try:
                    self.client_socket.shutdown(socket.SHUT_RDWR)
                    self.client_socket.close()
                except:
                    pass
            
            # Destroy the Tkinter window
            self.master.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root) 
    root.mainloop()