# Sports Game Recommendation System v19

A sports game recommendation prototype using AWS services including DynamoDB, S3 Vector Search, Bedrock, Athena, and Redshift for personalized game suggestions and intelligent data analytics.

## 🏗️ System Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           USER INTERACTION LAYER                               │
├─────────────────┬─────────────────┬─────────────────┬─────────────────────────┤
│  🎮 Game Recs   │  ⚙️ Pipeline    │  📊 Analytics   │  🧹 Cleanup             │
│  localhost:8081 │  /pipeline      │  Data Queries   │  Resource Management    │
└─────────────────┴─────────────────┴─────────────────┴─────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        FLASK WEB APPLICATION                                   │
│  • Route Handling    • S3 Image Serving    • Pipeline Management              │
│  • User Selection    • Real-time Status    • Configuration Management         │
└─────────────────────────────────────────────────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│ RECOMMENDATIONS │ │ DATA PIPELINE   │ │ RESOURCE MGMT   │
│                 │ │                 │ │                 │
│ 1. User selects │ │ 1. Config setup │ │ 1. AWS resource │
│    player ID    │ │ 2. Data gen     │ │    creation     │
│ 2. Query DynamoDB│ │ 3. DynamoDB     │ │ 2. IAM roles    │
│    for history  │ │ 4. Vector gen   │ │ 3. S3 buckets   │
│ 3. Vector search│ │ 5. S3 Tables    │ │ 4. Cleanup      │
│    S3 Vectors   │ │ 6. Glue ETL     │ │                 │
│ 4. Similarity   │ │                 │ │                 │
│    matching     │ │                 │ │                 │
│ 5. Category     │ │                 │ │                 │
│    grouping     │ │                 │ │                 │
└─────────────────┘ └─────────────────┘ └─────────────────┘
        │                  │                  │
        ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           AWS SERVICES LAYER                                   │
├─────────────────┬─────────────────┬─────────────────┬─────────────────────────┤
│   📊 DynamoDB   │  🧠 S3 Vectors  │ 🤖 Bedrock      │  🗄️ Data Storage       │
│                 │                 │                 │                         │
│ • Player gaming │ • Game vectors  │ • Embeddings    │ • S3 Buckets (data)     │
│   history       │ • 128-dim       │ • Titan models  │ • S3 Tables (analytics) │
│ • Game results  │   embeddings    │ • Vector gen    │ • Glue ETL (processing) │
│ • User profiles │ • Cosine        │ • Similarity    │ • CloudWatch (logging)  │
│ • Real-time     │   similarity    │   search        │ • IAM (permissions)     │
│   queries       │ • Index mgmt    │                 │                         │
└─────────────────┴─────────────────┴─────────────────┴─────────────────────────┘
```

## 🚀 Quick Start Guide

### Prerequisites
- **AWS Account** with appropriate permissions
- **AWS CLI** configured with credentials
- **Python 3.8+** with pip
- **Supported AWS Regions**: us-east-1, us-west-2, eu-west-1 (for S3 Vectors)

### One-Command Setup

> ⚠️ **WARNING: SECURITY GROUP MODIFICATION** ⚠️
> 
> The security group will be modified to open up port 80. Any EC2 instance sharing this security group will also have port 80 open up.

> ⚠️ **WARNING: DEVELOPMENT USE ONLY** ⚠️
> 
> This application uses HTTP (not HTTPS) and is intended for development and demonstration purposes only. DO NOT use this in a production environment.
>


```bash
# Clone and setup
git clone https://github.com/sid9325/personlization.git
cd personlization

# Run complete setup
python3 setup.py
```

### Launch System

```bash
# Step 1: Run data pipeline
python3 integration_pipeline.py

# Step 2: Launch web application
python3 web_recommendations.py
```

**Access Points:**
- **Main Application**: http://localhost:8081
- **Pipeline Management**: http://localhost:8081/pipeline

## 🎮 Sports & Games Coverage

### Supported Sports Categories (15 Total)

| Sport | Games Available | Example Games |
|-------|----------------|---------------|
| **Football** | 7 games | footy, studs, shins, soccerbros, 5v5 |
| **Cricket** | 7 games | gully, nets, IPL, MI, CSK, RCB |
| **Basketball** | 7 games | court, dunk, slam, rotate, boosh |
| **Hockey** | 7 games | puck, ice, sicky, goldy, PC |
| **Tennis** | 7 games | serve, ace, wimbledon, rally, smash |
| **Baseball** | 7 games | homerun, pitcher, batter, diamond |
| **Golf** | 7 games | driver, putt, eagle, birdie, fairway |
| **Swimming** | 7 games | freestyle, butterfly, backstroke |
| **Boxing** | 7 games | jab, hook, uppercut, knockout |
| **Racing** | 7 games | formula, nasca, sprint, circuit |
| **Volleyball** | 5 games | spike, block, dig, set, net |
| **Rugby** | 7 games | scrum, try, tackle, lineout, ruck |
| **Cycling** | 6 games | climb, peloton, stage, gear, wheel |
| **Wrestling** | 7 games | takedown, pin, grapple, mat, hold |
| **Skiing** | 7 games | slalom, downhill, moguls, jump |

**Total**: 105+ unique games with dedicated images and metadata

## 🔧 System Components

### Core Files Structure

```
vectortablesv19/
├── 🔧 setup.py                    # Environment setup & AWS resource creation
├── ⚙️ config.py                   # Configuration management & user input
├── 🌐 web_recommendations.py      # Flask web application & API endpoints
├── 🔄 integration_pipeline.py     # Pipeline orchestration & execution
├── 📊 data_generator.py           # Synthetic data generation (15 sports)
├── 🗄️ dynamodb_loader.py          # DynamoDB batch loading & table creation
├── 🧠 fixed_vector_storage.py     # S3 Vector setup & embedding generation
├── 📥 ingest_vectors.py           # Vector ingestion to S3 Vector index
├── 🏗️ glue_etl_complete.py        # Glue ETL job for S3 Tables processing
├── 🎯 recommendations.py          # Core recommendation engine
├── 🧹 cleanup.py                  # AWS resource cleanup
├── 📁 images/                     # Game images (105+ sports games)
├── 📄 templates/                  # Web interface templates
│   ├── index.html                 # Main recommendation interface
│   └── pipeline.html              # Pipeline management interface
└── 📖 README.md                   # This documentation
```

## 🌐 Web Interface Features

### Main Recommendation Interface (`/`)

- **User Selection**: Dropdown populated from DynamoDB users
- **Player Profile**: Gaming statistics and preferences
- **Categorized Recommendations**: Most played, favorite, location-based
- **Gaming History**: Top 10 most played games with images
- **Vector Visualization**: 3D interactive vector space representation
- **Sport-Specific Queries**: Dynamic loading of additional sport recommendations

### Pipeline Management Interface (`/pipeline`)

- **Configuration**: Project settings, record counts, AWS region
- **Real-time Monitoring**: Live pipeline status and progress
- **Log Streaming**: Real-time execution logs
- **Resource Management**: AWS resource creation and cleanup
- **Status Persistence**: Pipeline state saved across sessions

---

**Version**: v19 - Sports Game Recommendation System
**Last Updated**: September 2025