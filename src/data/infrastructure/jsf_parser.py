"""
Data Infrastructure: JsfParser

JSF (JavaServer Faces) HTML içeriğini parse eden utility sınıfı.
ViewState çıkarma, buton ID bulma gibi işlemler.
"""
import re
from typing import List, Optional


class JsfParser:
    """
    JSF HTML parsing utility.
    
    Sorumluluklar:
    - ViewState değeri çıkarma
    - Buton ID'si bulma
    - Form ID çıkarma
    """
    
    @staticmethod
    def extract_view_state(html_content: str) -> Optional[str]:
        """
        JSF ViewState değerini HTML'den çıkarır.
        
        Args:
            html_content: HTML içeriği
            
        Returns:
            ViewState değeri veya None
        """
        # Pattern 1: name="javax.faces.ViewState"
        match = re.search(
            r'name="javax\.faces\.ViewState".*?value="([^"]+)"', 
            html_content
        )
        if match:
            return match.group(1)
        
        # Pattern 2: id="...javax.faces.ViewState..."
        match = re.search(
            r'id="[^"]*javax\.faces\.ViewState.*?value="([^"]+)"', 
            html_content
        )
        return match.group(1) if match else None
    
    @staticmethod
    def find_button_id(
        html_content: str, 
        keywords: List[str], 
        fallback_id: Optional[str] = None
    ) -> Optional[str]:
        """
        HTML içinde buton ID'si arar.
        
        Args:
            html_content: HTML içeriği
            keywords: Aranacak keyword'ler (buton text içinde)
            fallback_id: Bulunamazsa dönülecek varsayılan ID
            
        Returns:
            Buton ID'si veya fallback değeri
        """
        try:
            for keyword in keywords:
                pattern = f'<button[^>]+id="([^"]+)"[^>]*>.*{keyword}.*?</button>'
                matches = re.findall(pattern, html_content, re.IGNORECASE | re.DOTALL)
                if matches:
                    return matches[0]
            return fallback_id
        except Exception:
            return fallback_id
    
    @staticmethod
    def find_ui_button_id(html_content: str) -> Optional[str]:
        """
        HTML içinde ui-button class'lı ilk butonu bulur.
        
        Returns:
            Buton ID'si veya None
        """
        match = re.search(
            r'<button[^>]+id="([^"]+)"[^>]+class="[^"]*ui-button[^"]*"', 
            html_content
        )
        return match.group(1) if match else None
    
    @staticmethod
    def extract_form_id(button_id: str, default: str = "servisUpdateForm") -> str:
        """
        Buton ID'sinden form ID'sini çıkarır.
        
        JSF convention: formId:buttonId şeklinde
        
        Args:
            button_id: Buton ID'si (örn: "servisUpdateForm:j_idt136")
            default: Varsayılan form ID
            
        Returns:
            Form ID'si
        """
        if ':' in button_id:
            return button_id.split(':')[0]
        return default
    
    @staticmethod
    def contains_login_form(html_content: str) -> bool:
        """HTML'de login formu var mı?"""
        return "j_username" in html_content and "j_password" in html_content
    
    @staticmethod
    def contains_success_indicators(html_content: str, indicators: List[str]) -> bool:
        """HTML'de başarı göstergeleri var mı?"""
        return any(indicator in html_content for indicator in indicators)
