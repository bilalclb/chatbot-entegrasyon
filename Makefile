PACKAGE_NAME = sohbet-botu
VERSION := $(shell grep "Version:" DEBIAN/control | cut -d' ' -f2)
BUILD_DIR = build
DEB_DIR = $(BUILD_DIR)/$(PACKAGE_NAME)_$(VERSION)
INSTALL_DIR = /opt/$(PACKAGE_NAME)

RED = \033[0;31m
GREEN = \033[0;32m
YELLOW = \033[0;33m
BLUE = \033[0;34m
NC = \033[0m

.PHONY: all clean build install uninstall purge test help dev-install dev-run logs status validate export test-service

all: build

help:
	@echo "$(BLUE)Sohbet Bot Debian Paket Yöneticisi$(NC)"
	@echo "==================================="
	@echo "$(GREEN)Üretim Komutları:$(NC)"
	@echo "  make build       - .deb paketi oluşturur"
	@echo "  make install     - Paketi kurar"
	@echo "  make uninstall   - Paketi kaldırır"
	@echo "  make purge       - Paket + tüm verileri kaldırır"
	@echo "  make validate    - Paket yapısını doğrular"
	@echo "  make export      - Export edilebilir paketi hazırlar"
	@echo ""
	@echo "$(YELLOW)Geliştirme Komutları:$(NC)"
	@echo "  make dev-install - Geliştirme ortamını kurar"
	@echo "  make dev-run     - Geliştirme modunda çalıştırır"
	@echo ""
	@echo "$(BLUE)Sistem Komutları:$(NC)"
	@echo "  make test        - Kurulu servisin durumunu kontrol eder"
	@echo "  make test-service - Servis + sertifika erişimini test eder"
	@echo "  make logs        - Servis loglarını gösterir"
	@echo "  make status      - Servis durumunu gösterir"
	@echo "  make clean       - Geçici dosyaları temizler"

clean:
	@echo "$(YELLOW)🧹 Geçici dosyalar temizleniyor...$(NC)"
	rm -rf $(BUILD_DIR) export
	rm -f *.deb
	find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	@echo "$(GREEN)✅ Temizlik tamamlandı$(NC)"

validate:
	@echo "$(BLUE)🔍 Paket yapısı doğrulanıyor...$(NC)"
	@if [ ! -d "DEBIAN" ]; then echo "$(RED)❌ DEBIAN/ klasörü yok$(NC)"; exit 1; fi
	@if [ ! -f "DEBIAN/control" ]; then echo "$(RED)❌ control dosyası eksik$(NC)"; exit 1; fi
	@if [ ! -f "DEBIAN/postinst" ]; then echo "$(RED)❌ postinst eksik$(NC)"; exit 1; fi
	@if [ ! -f "opt/sohbet-botu/main.py" ] && [ ! -f "opt/sohbet-botu/app.py" ]; then echo "$(RED)❌ main.py veya app.py eksik$(NC)"; exit 1; fi
	@if [ ! -f "opt/sohbet-botu/requirements.txt" ]; then echo "$(RED)❌ requirements.txt eksik$(NC)"; exit 1; fi
	@echo "$(GREEN)✅ Yapı doğrulandı$(NC)"

prepare: validate
	@echo "$(BLUE)📁 Paket yapısı hazırlanıyor...$(NC)"
	mkdir -p $(DEB_DIR)/DEBIAN
	mkdir -p $(DEB_DIR)/etc/systemd/system
	mkdir -p $(DEB_DIR)/etc/logrotate.d
	mkdir -p $(DEB_DIR)$(INSTALL_DIR)
	mkdir -p $(DEB_DIR)/var/log/$(PACKAGE_NAME)
	mkdir -p $(DEB_DIR)/var/lib/$(PACKAGE_NAME)

build: clean prepare
	@echo "$(BLUE)📦 Debian paketi oluşturuluyor...$(NC)"
	cp DEBIAN/control $(DEB_DIR)/DEBIAN/
	cp DEBIAN/postinst $(DEB_DIR)/DEBIAN/
	chmod 755 $(DEB_DIR)/DEBIAN/postinst
	chmod 644 $(DEB_DIR)/DEBIAN/control

	cp lib/systemd/system/$(PACKAGE_NAME).service $(DEB_DIR)/etc/systemd/system/
	chmod 644 $(DEB_DIR)/etc/systemd/system/$(PACKAGE_NAME).service

	rsync -av --progress --exclude 'build/' \
		--exclude '.git/' \
		--exclude '__pycache__/' \
		--exclude '*.pyc' \
		--exclude 'venv/' \
		--exclude '.env' \
		--exclude 'tmp/' \
		./ $(DEB_DIR)$(INSTALL_DIR)/

	@echo "$(BLUE)📝 .env.example oluşturuluyor...$(NC)"
	echo "DEBUG=false\nPORT=8000\nDATABASE_URL=postgresql://user:pass@host:5432/db" > $(DEB_DIR)$(INSTALL_DIR)/.env.example

	find $(DEB_DIR)$(INSTALL_DIR) -type d -exec chmod 755 {} \;
	find $(DEB_DIR)$(INSTALL_DIR) -type f -exec chmod 644 {} \;
	find $(DEB_DIR)$(INSTALL_DIR) -name "*.py" -exec chmod 755 {} \;
	find $(DEB_DIR)$(INSTALL_DIR) -name "*.sh" -exec chmod 755 {} \;

	dpkg-deb --build $(DEB_DIR) $(PACKAGE_NAME)_$(VERSION).deb

	@echo "$(GREEN)✅ Paket oluşturuldu: $(PACKAGE_NAME)_$(VERSION).deb$(NC)"
	@ls -lh $(PACKAGE_NAME)_$(VERSION).deb

install:
	@echo "$(BLUE)📦 Paket kuruluyor...$(NC)"
	sudo dpkg -i $(PACKAGE_NAME)_$(VERSION).deb || \
	{ echo "$(YELLOW)⚠️ Bağımlılık eksik olabilir. Düzeltmek için: sudo apt --fix-broken install$(NC)"; exit 1; }

uninstall:
	@echo "$(YELLOW)🧹 Paket kaldırılıyor...$(NC)"
	sudo dpkg -r $(PACKAGE_NAME)

purge:
	@echo "$(RED)🔥 Paket + verileri kaldırılıyor...$(NC)"
	sudo dpkg -P $(PACKAGE_NAME)

status:
	@echo "$(BLUE)📋 Sohbet Botu Servisi:$(NC)"
	systemctl status $(PACKAGE_NAME).service
	@echo "$(BLUE)📋 FastAPI Servisi:$(NC)"
	systemctl status fastapi.service
	@echo "$(BLUE)📋 Ollama Servisi:$(NC)"
	systemctl status ollama.service

logs:
	@echo "$(BLUE)📄 Sohbet Botu Logları:$(NC)"
	journalctl -u $(PACKAGE_NAME).service -f
	@echo "$(BLUE)📄 FastAPI Logları:$(NC)"
	journalctl -u fastapi.service -f
	@echo "$(BLUE)📄 Ollama Logları:$(NC)"
	journalctl -u ollama.service -f

test:
	@echo "$(BLUE)🔍 Servis kontrol ediliyor...$(NC)"
	systemctl is-active --quiet $(PACKAGE_NAME).service && \
	echo "$(GREEN)✅ Servis çalışıyor$(NC)" || \
	echo "$(RED)❌ Servis çalışmıyor$(NC)"

test-service:
	@echo "$(BLUE)🔍 Sertifika ve servis testi başlatılıyor...$(NC)"
	@if [ ! -f /home/celeb/.postgresql/postgresql.crt ]; then \
		echo "$(RED)❌ Sertifika dosyası eksik: /home/celeb/.postgresql/postgresql.crt$(NC)"; exit 1; \
	fi
	@if ! sudo -u celeb test -r /home/celeb/.postgresql/postgresql.crt; then \
		echo "$(RED)❌ Sertifikaya erişim yok (permission denied)$(NC)"; exit 1; \
	fi
	@echo "$(GREEN)✅ Sertifika erişimi başarılı$(NC)"
	@echo "$(BLUE)🔄 Servis yeniden başlatılıyor...$(NC)"
	@sudo systemctl restart $(PACKAGE_NAME).service
	@sleep 2
	@systemctl is-active --quiet $(PACKAGE_NAME).service && \
		echo "$(GREEN)✅ Servis çalışıyor$(NC)" || \
		{ echo "$(RED)❌ Servis çalışmıyor$(NC)"; journalctl -n 20 -u $(PACKAGE_NAME).service; exit 1; }

export:
	@echo "$(BLUE)📤 Paket dışa aktarılıyor...$(NC)"
	mkdir -p export
	cp $(PACKAGE_NAME)_$(VERSION).deb export/
	@echo "$(GREEN)✅ Export hazır: export/$(PACKAGE_NAME)_$(VERSION).deb$(NC)"

dev-install:
	@echo "$(BLUE)🐍 Geliştirme ortamı kuruluyor...$(NC)"
	python3 -m venv venv
	source venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt
	@echo "$(GREEN)✅ Ort

# Makefile, projemizde sık yapılan görevleri otomatikleştiren bir dosyadır.
# .deb paket oluşturma, kurulum, kaldırma ve servislere ait log ve durum kontrolünü tek komutla yönetmemizi sağlar.
# Geliştirme ortamı hazırlığı ve temizlik işlemlerini de kolaylaştırır.
# Böylece hem geliştirme hem dağıtım süreçleri hızlı, güvenli ve standart bir şekilde yürütülür.