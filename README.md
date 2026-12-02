# Daflow

<p align="center">
  <img src="./daflowlogoblue.png" alt="Daflow logo" width="100" />
</p>

<p align="center"><strong>Visual Data Analytics & Workflow Automation Platform</strong></p>

<p align="center">
  <a href="https://daflow-kappa.vercel.app/">Canlı Uygulama</a> ·
  <a href="./docs/ALGORITHMS.md">Algoritmalar</a>
</p>

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?logo=duckdb&logoColor=black)
![Supabase](https://img.shields.io/badge/Supabase-3FCF8E?logo=supabase&logoColor=white)

## Proje Hakkında

Daflow, verilerin içe aktarılmasından analiz edilmesine, görselleştirilmesine ve raporlanmasına kadar uzanan süreçleri tek bir platformda birleştiren, node tabanlı bir veri analitiği ve iş akışı otomasyon uygulamasıdır.

Sürükle-bırak tabanlı görsel editör sayesinde kullanıcılar veri kaynaklarını, veri işleme adımlarını ve analiz bileşenlerini birbirine bağlayarak tekrar kullanılabilir iş akışları oluşturabilir. SQL desteği, istatistiksel analiz ve makine öğrenmesi bileşenleri ile görsel analitik yaklaşımını bir araya getirir.

Daflow, bilgisayar mühendisliği bitirme projesi kapsamında geliştirilmiştir.

## Analiz Yaşam Döngüsü

```mermaid
flowchart LR
    A[Veri Kaynakları] --> B[Veri Hazırlama]
    B --> C[SQL ve Dönüştürme]
    C --> D[Veri Analizi]
    D --> E[Görselleştirme]
    E --> F[Dashboard ve Rapor]
    F --> G[Veri Dışa Aktarma]
```

Bu akış örnek bir kullanım senaryosudur; kullanıcılar node'ları ihtiyaçlarına göre farklı şekillerde bağlayabilir.

## Temel Özellikler

| Modül | Açıklama |
| --- | --- |
| Görsel Workflow Editörü | React Flow tabanlı sürükle-bırak editör, node bağlantıları ve iş akışı oluşturma |
| Veri Kaynakları | CSV ve Excel dosyaları, veritabanı sorguları, veri önizleme |
| Veri Hazırlama | Eksik değerler, tekrar eden kayıtlar, sütun tipleri, satır filtreleme |
| SQL Analizi | DuckDB ile önceki node'dan gelen veri üzerinde SQL sorguları ve CTE kullanımı |
| Veri Dönüştürme | Veri setlerini birleştirme (join) |
| İstatistiksel Analiz | Betimsel istatistikler, korelasyon, dağılım ve zaman serisi analizi |
| Anomali Tespiti | Standart anomali tespiti ve CCSG-SG yaklaşımı |
| Makine Öğrenmesi | Eğitim/test veri ayrımı ve model bileşenleri |
| Büyük Veri İşleme | Parçalı işleme, MapReduce benzeri toplulaştırma, Spark benzeri gruplama ve veri profilleme |
| Veri Görselleştirme | Çizgi, sütun, dağılım, ısı haritası, KPI ve diğer grafik türleri |
| Dashboard ve Raporlama | Analiz sonuçlarından dashboard ve rapor oluşturma |
| Dışa Aktarma | Excel, CSV ve JSON çıktıları |
| Workspace ve İş Birliği | Projeler, ekip üyeleri, roller, davetler, yorumlar ve aktivite kayıtları |
| AI Destekli Özellikler | Yapay zekâ servisleriyle analiz ve raporlama desteği |

Büyük veri node'ları mevcut Python tabanlı işleme yaklaşımını kullanır; ayrı bir Apache Spark kümesi gerektirdiği anlamına gelmez.

## SQL Code Node

Daflow, SQL sorgularını görsel iş akışına dahil etmek için DuckDB'nin bellek içi sorgu motorunu kullanır. Önceki node'dan gelen DataFrame, `input_data` isimli tablo olarak sorgulanabilir.

Örneğin, satış verisi üzerinde bölgesel performans analizi:

```sql
SELECT
    region,
    COUNT(*) AS transaction_count,
    SUM(sales_amount) AS total_sales,
    AVG(sales_amount) AS average_sale
FROM input_data
GROUP BY region
ORDER BY total_sales DESC;
```

Bu örnekte veri setinde `region` ve `sales_amount` sütunlarının bulunduğu varsayılmıştır. Sorgu sonucu sonraki analiz veya görselleştirme node'larına aktarılabilir.

## CCSG-SG Anomali Tespiti

**Conformal Copula Surprise with Stability Gating (CCSG-SG)**, çok değişkenli sayısal verilerde olağandışı gözlemleri belirlemeyi amaçlayan bir anomali skorlama yaklaşımıdır.

Daflow'daki uygulama şu adımları içerir:

1. Sayısal değişkenlerin ampirik dağılım sıralarıyla normalize edilmesi.
2. Gaussian copula yoğunluğu yaklaşımıyla olağandışılık skorunun hesaplanması.
3. Geçmiş gözlemler üzerinden kayan pencere conformal p-değerinin hesaplanması.
4. Surprise skorunun elde edilmesi.
5. Pencere varyansına dayalı kararlılık ölçümü ve gating işlemi.
6. Nihai anomali skorunun hesaplanması.

Nihai skor: `A_t = G_t × S_t`.

Bu yöntem Daflow içinde ayrı bir analiz node'u olarak uygulanmıştır. Performans üstünlüğüne veya gerçek zamanlı istatistiksel garantiye ilişkin doğrulanmamış bir iddia içermez.

Kaynak: [CCSG-SG uygulaması](./backend/app/nodes/analysis/ccsg_sg_anomaly.py).

## Sistem Mimarisi

```mermaid
flowchart TD
    U[Kullanıcı] --> F[React / TypeScript]
    F -->|HTTP API| B[FastAPI]
    F -->|Kimlik doğrulama| S[Supabase Auth]
    B --> E[Workflow Execution Engine]
    E --> N[Node Registry]
    N --> P[pandas / NumPy / SciPy]
    N --> D[DuckDB / scikit-learn]
    B --> DB[Supabase / PostgreSQL / Storage]
    B -. Opsiyonel görev kuyruğu .-> R[Redis / Celery]
```

## Kullanılan Teknolojiler

| Katman | Teknolojiler |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Workflow Canvas | React Flow, Zustand |
| Görselleştirme | Chart.js, Apache ECharts |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Veri Analizi | pandas, NumPy, SciPy, scikit-learn |
| SQL ve Dosya İşleme | DuckDB, openpyxl, PyArrow |
| Veritabanı ve Kimlik Doğrulama | Supabase, PostgreSQL, Supabase Auth |
| Görev Kuyruğu (opsiyonel) | Celery, Redis |
| Raporlama | ReportLab, Pillow |
| Test | pytest, Hypothesis, Vitest |
| Deployment | Vercel, Render, Docker |

## Proje Yapısı

```text
daflow/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpointleri
│   │   ├── core/         # Workflow engine ve node registry
│   │   ├── nodes/        # Veri işleme ve analiz node'ları
│   │   ├── schemas/      # Veri modelleri
│   │   └── services/     # Uygulama servisleri
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── features/
│   │   ├── pages/
│   │   ├── store/
│   │   └── utils/
│   └── package.json
├── supabase/
│   └── migrations/
├── docs/
├── Dockerfile
├── docker-compose.yml
└── render.yaml
```

## Yerel Kurulum

Gereksinimler: Git, Python 3.11, Node.js 20 ve uyumlu npm sürümü, bir Supabase projesi.

### 1. Depoyu klonlayın

```bash
git clone https://github.com/ArmanKesiktas/daflow.git
cd daflow
```

### 2. Ortam değişkenlerini hazırlayın

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Backend için Supabase bağlantı bilgilerini, JWT yapılandırmasını ve izin verilen origin ayarlarını; frontend için `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` ve `VITE_API_BASE_URL` değerlerini kendi ortamınıza göre düzenleyin. Gerekli AI ve opsiyonel görev kuyruğu ayarları için örnek dosyaları inceleyin.

Supabase veritabanı şemasını hazırlamak için [migration dosyalarını](./supabase/migrations/) inceleyin ve kendi Supabase projenize uygulayın. Service key, JWT secret ve AI API anahtarları yalnızca sunucu tarafında saklanmalıdır.

### 3. Backend'i başlatın

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Windows PowerShell'de sanal ortam aktivasyonu: `.\.venv\Scripts\Activate.ps1`.

API: http://127.0.0.1:8000  
Swagger: http://127.0.0.1:8000/docs  
Health check: http://127.0.0.1:8000/health

### 4. Frontend'i başlatın

Yeni bir terminalde, depo kökünden:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Uygulama: http://127.0.0.1:5173

### Docker

Depo kökünde çok aşamalı bir Dockerfile bulunmaktadır. Docker Compose yapılandırması da mevcuttur; ancak mevcut sürümde başvurduğu `backend/Dockerfile` dosyası depoda bulunmadığından Compose akışı ek düzenleme gerektirir. Yukarıdaki yerel kurulum adımları önerilen başlangıç yöntemidir.

## Testler

Backend (backend klasöründe):

```bash
python -m pytest
```

Frontend (frontend klasöründe):

```bash
npm run test
npm run build
```

Depodaki testler SQL node davranışları, veri dışa aktarma, AI raporlama, workflow şablonları ve bazı frontend bileşenlerini kapsar.

## Proje Durumu

Daflow geliştirme aşamasındaki bir analitik platformudur. Yeni node'lar, analiz yetenekleri ve kullanıcı deneyimi üzerinde geliştirmeler yapılabilir. Canlı ortam erişimi, kullanılan harici servislerin yapılandırmasına ve kullanılabilirliğine bağlıdır.

## Geliştirici

**Arman Kesiktaş** — Bilgisayar Mühendisi

[GitHub Profili](https://github.com/ArmanKesiktas)
