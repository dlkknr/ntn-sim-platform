# UML ve Akış Diyagramları — NTN Simülasyon Platformu

## 1. Use-Case Diyagramı
```mermaid
flowchart LR
    U[Araştırmacı / Kullanıcı]
    E[Simülasyon Motoru<br/>MATLAB / Mock]
    R[Veri Deposu<br/>JSON / SQLite]

    subgraph S [NTN Simülasyon Platformu]
        UC1((Senaryo Oluşturma<br/>Builder & Seed))
        UC2((Simülasyon Başlatma<br/>Async Job Queue))
        UC3((İlerleme / Olay İzleme<br/>Observer / EventBus))
        UC4((Sonuç & SHA-256<br/>Doğrulama))
        UC5((Rapor & MAT/JSON<br/>Çıktısı Alma))
    end

    U --> UC1
    U --> UC2
    U --> UC3
    U --> UC4
    U --> UC5
    UC2 --> E
    UC4 --> R
    UC5 --> R
```

## 2. Sınıf (Class) Diyagramı
```mermaid
classDiagram
    class SimulationEnginePort {
        <<interface>>
        +run(scenario: dict) dict
    }
    class RepositoryPort {
        <<interface>>
        +save(run_data: dict) str
        +list_runs() list
    }
    class MatlabEngineAdapter {
        +run(scenario: dict) dict
    }
    class MockEngineAdapter {
        +run(scenario: dict) dict
    }
    class JsonSqliteRepository {
        +save(run_data: dict) str
        +list_runs() list
    }
    class JobQueue {
        +enqueue(cmd: Command)
        +process()
    }
    class EventBus {
        +subscribe(event, fn)
        +publish(event, data)
    }
    class ScenarioBuilder {
        +with_seed(seed: int)
        +with_constellation(strategy)
        +build() dict
    }

    SimulationEnginePort <|.. MatlabEngineAdapter
    SimulationEnginePort <|.. MockEngineAdapter
    RepositoryPort <|.. JsonSqliteRepository
    JobQueue --> SimulationEnginePort : çalıştırır
    JobQueue --> RepositoryPort : kaydeder
    JobQueue --> EventBus : olay yayınlar
    ScenarioBuilder ..> JobQueue : senaryo üretir
```

## 3. Ana Senaryo Sıra (Sequence) Diyagramı
```mermaid
sequenceDiagram
    actor K as Kullanıcı
    participant API as Presentation API
    participant B as ScenarioBuilder
    participant Q as JobQueue
    participant E as SimulationEnginePort<br/>(MATLAB/Mock)
    participant R as RepositoryPort
    participant EB as EventBus

    K->>API: Senaryo & Seed gönder
    API->>B: Senaryo oluştur (v1.0.0)
    B-->>API: Doğrulanmış senaryo
    API->>Q: Command ekle (enqueue)
    API-->>K: İş ID döndür (Asenkron)
    Q->>EB: JOB_STARTED yayınla
    Q->>E: run(scenario)
    E-->>Q: Sonuç + SHA-256 hash
    Q->>R: save(run_data)
    Q->>EB: JOB_COMPLETED yayınla
    K->>API: Sonuç / Rapor sorgula
    API-->>K: JSON/MAT sonuç & hash
```

## 4. Sistem Akış (Flowchart) Diyagramı
```mermaid
flowchart TD
    A([Başla]) --> B[Senaryo parametrelerini & seed'i gir]
    B --> C{Şema v1.0.0<br/>geçerli mi?}
    C -- Hayır --> D[Hata mesajı döndür]
    D --> B
    C -- Evet --> E[Asenkron iş kuyruğuna al]
    E --> F{Motor seçimi}
    F -- MATLAB --> G[MatlabEngineAdapter çalıştır]
    F -- Mock --> H[MockEngineAdapter çalıştır]
    G --> I[Deterministik sonuç + SHA-256 üret]
    H --> I
    I --> J[JSON/SQLite deposuna kaydet]
    J --> K[Rapor / Arayüzde göster]
    K --> L([Bitiş])
```