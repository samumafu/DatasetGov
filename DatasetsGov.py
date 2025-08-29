import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

class DatasetDownloader:
    def __init__(self, chromedriver_path, download_path):
        """
        Inicializar el descargador de datasets
        
        Args:
            chromedriver_path (str): Ruta al ejecutable de ChromeDriver
            download_path (str): Ruta donde se descargarán los archivos
        """
        self.chromedriver_path = chromedriver_path
        self.download_path = download_path
        self.driver = None
        
        # Crear carpeta de descargas si no existe
        if not os.path.exists(self.download_path):
            os.makedirs(self.download_path)
    
    def setup_driver(self):
        """Configurar el driver de Chrome con opciones de descarga"""
        chrome_options = Options()
        
        # Configuraciones para descargas
        prefs = {
            "download.default_directory": self.download_path,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        # Configuraciones adicionales
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Crear servicio con la ruta del chromedriver
        service = Service(self.chromedriver_path)
        
        # Inicializar driver
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return self.driver
    
    def search_dataset(self, search_term):
        """
        Buscar un dataset específico en datos.gov.co
        
        Args:
            search_term (str): Término de búsqueda
        """
        try:
            print(f"Navegando a datos.gov.co...")
            self.driver.get("https://www.datos.gov.co")
            
            # Esperar a que la página cargue
            wait = WebDriverWait(self.driver, 10)
            
            # Buscar el campo de búsqueda
            search_box = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='search'], input[name='q'], .search-input, #search"))
            )
            
            print(f"Realizando búsqueda: {search_term}")
            search_box.clear()
            search_box.send_keys(search_term)
            
            # Buscar y hacer clic en el botón de búsqueda
            search_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit'], .search-button, .btn-search")
            search_button.click()
            
            # Esperar a que los resultados carguen
            time.sleep(3)
            
            return True
            
        except Exception as e:
            print(f"Error durante la búsqueda: {str(e)}")
            return False
    
    def find_downloadable_datasets(self):
        """Encontrar datasets descargables en los resultados"""
        try:
            print("Buscando datasets descargables...")
            
            # Esperar a que los resultados carguen
            wait = WebDriverWait(self.driver, 10)
            
            # Buscar elementos que contengan datasets
            dataset_links = self.driver.find_elements(By.CSS_SELECTOR, 
                "a[href*='dataset'], a[href*='datos'], .dataset-link, .result-item a")
            
            if not dataset_links:
                print("No se encontraron datasets en los resultados")
                return []
            
            print(f"Se encontraron {len(dataset_links)} posibles datasets")
            return dataset_links[:5]  # Limitar a los primeros 5 resultados
            
        except Exception as e:
            print(f"Error buscando datasets: {str(e)}")
            return []
    
    def download_dataset(self, dataset_link):
        """
        Intentar descargar un dataset específico
        
        Args:
            dataset_link: Elemento web del enlace al dataset
        """
        try:
            # Hacer clic en el enlace del dataset
            dataset_url = dataset_link.get_attribute('href')
            print(f"Accediendo al dataset: {dataset_url}")
            
            self.driver.get(dataset_url)
            time.sleep(3)
            
            # Buscar botones/enlaces de descarga
            download_selectors = [
                "a[href*='.csv']", "a[href*='.xlsx']", "a[href*='.xls']",
                ".download-btn", ".btn-download", "button[title*='Descargar']",
                "a[title*='Descargar']", "a[title*='Download']",
                ".resource-url-analytics[href*='.csv']",
                ".resource-url-analytics[href*='.xlsx']"
            ]
            
            download_element = None
            for selector in download_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        download_element = elements[0]
                        break
                except:
                    continue
            
            if download_element:
                download_url = download_element.get_attribute('href')
                print(f"Descargando desde: {download_url}")
                
                # Hacer clic para descargar
                download_element.click()
                
                # Esperar a que inicie la descarga
                time.sleep(5)
                
                print("Descarga iniciada exitosamente")
                return True
            else:
                print("No se encontró enlace de descarga en este dataset")
                return False
                
        except Exception as e:
            print(f"Error descargando dataset: {str(e)}")
            return False
    
    def wait_for_download_complete(self, timeout=60):
        """Esperar a que se complete la descarga"""
        print("Esperando que se complete la descarga...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            # Buscar archivos .crdownload (archivos parciales de Chrome)
            temp_files = [f for f in os.listdir(self.download_path) if f.endswith('.crdownload')]
            
            if not temp_files:
                print("Descarga completada")
                return True
                
            time.sleep(2)
        
        print("Timeout esperando la descarga")
        return False
    
    def run_automation(self, search_terms):
        """
        Ejecutar la automatización completa
        
        Args:
            search_terms (list): Lista de términos de búsqueda
        """
        try:
            # Configurar driver
            self.setup_driver()
            
            downloaded_count = 0
            
            for search_term in search_terms:
                print(f"\n{'='*50}")
                print(f"Procesando búsqueda: {search_term}")
                print(f"{'='*50}")
                
                # Realizar búsqueda
                if not self.search_dataset(search_term):
                    continue
                
                # Encontrar datasets
                dataset_links = self.find_downloadable_datasets()
                
                if not dataset_links:
                    print(f"No se encontraron datasets para: {search_term}")
                    continue
                
                # Intentar descargar el primer dataset encontrado
                for i, link in enumerate(dataset_links):
                    print(f"\nIntentando descargar dataset {i+1}/{len(dataset_links)}")
                    
                    if self.download_dataset(link):
                        self.wait_for_download_complete()
                        downloaded_count += 1
                        break  # Salir del loop si la descarga fue exitosa
                    
                    # Volver a la página de resultados
                    self.driver.back()
                    time.sleep(2)
                
                # Pausa entre búsquedas
                time.sleep(3)
            
            print(f"\n{'='*50}")
            print(f"Proceso completado. Datasets descargados: {downloaded_count}")
            print(f"Archivos guardados en: {self.download_path}")
            print(f"{'='*50}")
            
        except Exception as e:
            print(f"Error en la automatización: {str(e)}")
        
        finally:
            if self.driver:
                self.driver.quit()
                print("Driver cerrado")


def main():
    # Configuración de rutas
    CHROMEDRIVER_PATH = r"C:\Users\isamu\Desktop\HerramientasComputacionales\Sellenium\chromedriver-win64\chromedriver-win64\chromedriver.exe"
    DOWNLOAD_PATH = r"C:\Users\isamu\Desktop\Selenium\Datasets"
    
    # Términos de búsqueda (puedes modificar estos)
    search_terms = [
        "población",
        "educación",
        "salud",
        "transporte",
        "economía"
    ]
    
    # Crear instancia del descargador
    downloader = DatasetDownloader(CHROMEDRIVER_PATH, DOWNLOAD_PATH)
    
    # Ejecutar automatización
    downloader.run_automation(search_terms)


if __name__ == "__main__":
    main()