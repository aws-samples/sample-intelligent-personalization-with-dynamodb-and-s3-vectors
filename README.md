# 🎮 Sports Game Recommendation System

**An intelligent, AI-powered sports game recommendation engine built on AWS cloud services**

This project demonstrates a complete end-to-end pipeline that generates personalized game recommendations using vector similarity search, synthetic data generation, and modern web technologies. The system processes user gaming history, generates AI embeddings, and provides real-time recommendations through an interactive web interface.

---

## 📋 Table of Contents

- [🎯 What This Project Does](#-what-this-project-does)
- [🏗️ System Architecture](#️-system-architecture)
- [🔧 AWS Services Used](#-aws-services-used)
- [📊 Data Flow & Workflow](#-data-flow--workflow)
- [🎮 Sports Coverage](#-sports-coverage)
- [🚀 Quick Start](#-quick-start)
- [📁 Project Structure](#-project-structure)
- [🌐 Web Interface](#-web-interface)
- [🤖 How Recommendations Work](#-how-recommendations-work)
- [⚙️ Configuration Options](#️-configuration-options)
- [🧹 Resource Management](#-resource-management)
- [🔍 Technical Deep Dive](#-technical-deep-dive)

---

## 🎯 What This Project Does

This system creates **personalized sports game recommendations** by:

1. **Generating synthetic gaming data** for multiple users across 15+ sports categories
2. **Storing user gaming history** in DynamoDB with detailed game results and preferences
3. **Creating AI embeddings** using Amazon Bedrock to understand game similarities
4. **Building a vector search index** with S3 Vectors for fast similarity matching
5. **Providing real-time recommendations** through a modern web interface
6. **Visualizing recommendations** with 3D vector space representations

**Example Use Case**: A user who frequently plays football games like "footy" and "studs" will receive recommendations for similar football games they haven't tried, plus cross-sport suggestions based on their gaming patterns and location.

---

## 🏗️ System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER INTERFACE LAYER                        │
│  🌐 Web App (Flask) │ 📱 API Endpoints │ 🎨 Interactive UI    │
└─────────────────────┬───────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────────┐
│                 RECOMMENDATION ENGINE                           │
│  🎯 Multi-Strategy Recommendations │ 🔍 Vector Similarity      │
│  📊 User Profiling │ 🏆 Category Matching │ 🌍 Location-Based │
└─────────────────────┬───────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────────┐
│                   DATA PROCESSING LAYER                        │
│  🧠 AI Embeddings (Bedrock) │ 📈 ETL Pipeline (Glue)          │
│  🔄 Data Generation │ 📥 Vector Ingestion │ 🗄️ Data Storage   │
└─────────────────────┬───────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────────┐
│                    AWS SERVICES LAYER                          │
│  📊 DynamoDB │ 🧠 S3 Vectors │ 🤖 Bedrock │ 🗄️ S3 Tables     │
│  ⚙️ Glue ETL │ 📁 S3 Storage │ 🔐 IAM │ 📝 CloudWatch        │
└─────────────────────────────────────────────────────────────────┘
```

### Component Interaction Flow

```
[User Request] → [Flask Web App] → [Recommendation Engine] → [Vector Search]
                                                                    ↓
[DynamoDB Query] ← [User Profile Analysis] ← [S3 Vector Index] ← [Bedrock AI]
       ↓
[Game History] → [Similarity Matching] → [Category Filtering] → [Final Recommendations]
```

---

## 🔧 AWS Services Used

### Core Services

| Service | Purpose | Usage in Project |
|---------|---------|------------------|
| **🗄️ DynamoDB** | NoSQL Database | Stores user gaming history, game results, preferences, and session data |
| **🧠 S3 Vectors** | Vector Search | Performs similarity search on 128-dimensional game embeddings |
| **🤖 Amazon Bedrock** | AI/ML Service | Generates semantic embeddings using Titan text model |
| **📊 S3 Tables** | Data Lake | Stores processed data for advanced analytics queries |
| **⚙️ AWS Glue** | ETL Service | Processes and transforms data for analytics |
| **📁 Amazon S3** | Object Storage | Stores data files, images, and ETL scripts |
| **🔐 IAM** | Security | Manages permissions and roles for all services |

### Supporting Services

- **📝 CloudWatch**: Logging and monitoring
- **🌐 EC2**: Optional deployment platform
- **🔧 STS**: AWS credential management

---

## 📊 Data Flow & Workflow

### 8-Step Pipeline Process

```
1️⃣ CONFIGURATION
   ├── User inputs: records count, players, project name, region
   ├── Resource naming with unique suffixes
   └── AWS credential validation

2️⃣ DATA GENERATION
   ├── Creates synthetic gaming data for 15 sports
   ├── Generates realistic user profiles and game results
   └── Saves as Parquet files in S3

3️⃣ DYNAMODB LOADING
   ├── Reads Parquet data from S3
   ├── Transforms data for DynamoDB format
   └── Batch inserts with composite keys

4️⃣ VECTOR STORAGE SETUP
   ├── Creates S3 Vector bucket and index
   ├── Generates embeddings using Bedrock Titan
   └── Prepares vector data with metadata

5️⃣ VECTOR INGESTION
   ├── Ingests vectors into S3 Vector index
   ├── Batch processing (500 vectors per batch)
   └── Enables similarity search capabilities

6️⃣ S3 TABLES SETUP
   ├── Creates S3 Tables bucket for analytics
   ├── Sets up database and table structure
   └── Prepares for ETL processing

7️⃣ GLUE ROLE SETUP
   ├── Creates IAM roles for Glue service
   ├── Attaches necessary policies
   └── Enables S3 Tables access

8️⃣ GLUE ETL PROCESSING
   ├── Creates and runs Glue ETL job
   ├── Processes data into S3 Tables format
   └── Enables advanced analytics queries
```

### Data Transformation Journey

```
Raw Gaming Data → Parquet Files → DynamoDB Records → AI Embeddings → Vector Index → Recommendations
                                                                                          ↓
Analytics Queries ← S3 Tables ← Glue ETL ← Processed Data ← User Profiles ← Gaming History
```

---

## 🎮 Sports Coverage

### 15 Sports Categories with 105+ Games
### Note: The names of the games are just for demonstration purposes and is not actually referencing any actual teams. 

| Sport Category | Games Count | Example Games | Key Features |
|----------------|-------------|---------------|--------------|
| **⚽ Football** | 7 games | footy, studs, shins, soccerbros, 5v5 | Team sports, strategy-based |
| **🏏 Cricket** | 7 games | gully, nets, IPL, MI, CSK, RCB | Turn-based, statistical |
| **🏀 Basketball** | 7 games | court, dunk, slam, rotate, boosh | Fast-paced, skill-based |
| **🏒 Hockey** | 7 games | puck, ice, sicky, goldy, PC | Team coordination, speed |
| **🎾 Tennis** | 7 games | serve, ace, wimbledon, rally, smash | Individual skill, precision |
| **⚾ Baseball** | 7 games | homerun, pitcher, batter, diamond | Statistical, strategic |
| **⛳ Golf** | 7 games | driver, putt, eagle, birdie, fairway | Precision, patience |
| **🏊 Swimming** | 7 games | freestyle, butterfly, backstroke | Endurance, technique |
| **🥊 Boxing** | 7 games | jab, hook, uppercut, knockout | Combat, timing |
| **🏎️ Racing** | 7 games | formula, nasca, sprint, circuit | Speed, reflexes |
| **🏐 Volleyball** | 5 games | spike, block, dig, set, net | Team coordination |
| **🏉 Rugby** | 7 games | scrum, try, tackle, lineout, ruck | Physical, strategic |
| **🚴 Cycling** | 6 games | climb, peloton, stage, gear, wheel | Endurance, strategy |
| **🤼 Wrestling** | 7 games | takedown, pin, grapple, mat, hold | Combat, technique |
| **⛷️ Skiing** | 7 games | slalom, downhill, moguls, jump | Precision, speed |

**Each game includes:**
- Unique visual assets (PNG images)
- Metadata (category, difficulty, popularity)
- Embedding vectors for similarity matching
- User interaction tracking

---

## 🚀 Quick Start

### Prerequisites

```bash
# Required
✅ AWS Account with appropriate permissions
✅ AWS CLI configured with credentials  
✅ Python 3.8+ with pip
✅ Supported regions: us-east-1, us-west-2, eu-west-1

# Permissions needed
- DynamoDB: CreateTable, PutItem, Scan, Query
- S3: CreateBucket, PutObject, GetObject
- S3 Vectors: CreateVectorBucket, CreateIndex, PutVectors, QueryVectors
- Bedrock: InvokeModel (Titan text model)
- Glue: CreateJob, StartJobRun, GetJobRun
- IAM: CreateRole, AttachRolePolicy
```

### Installation & Setup

```bash
# 1. Clone the repository
git clone <repository-url>
cd sports-recommendation-system

# 2. Run automated setup (handles everything)
python3 setup.py

# 3. Start the data pipeline
python3 integration_pipeline.py

# 4. Launch web application
python3 web_recommendations.py
```

### Access Points

- **🎮 Main Application**: http://localhost:8081
- **⚙️ Pipeline Management**: http://localhost:8081/pipeline
- **📊 Real-time Monitoring**: Built into web interface

---

## 📁 Project Structure

```
sports-recommendation-system/
├── 🔧 Core Pipeline Files
│   ├── setup.py                    # Environment setup & AWS resource creation
│   ├── config.py                   # Configuration management & validation
│   ├── integration_pipeline.py     # Main pipeline orchestration
│   └── cleanup.py                  # Complete resource cleanup
│
├── 📊 Data Processing
│   ├── data_generator.py           # Synthetic data generation (15 sports)
│   ├── dynamodb_loader.py          # DynamoDB operations & batch loading
│   ├── fixed_vector_storage.py     # S3 Vector setup & embedding generation
│   ├── ingest_vectors.py           # Vector ingestion to S3 Vector index
│   └── glue_etl_complete.py        # Glue ETL job creation & execution
│
├── 🎯 Recommendation Engine
│   ├── recommendations.py          # Core recommendation algorithms
│   └── interactive_recommendations.py  # CLI recommendation interface
│
├── 🌐 Web Application
│   ├── web_recommendations.py      # Flask app with API endpoints
│   └── templates/
│       ├── index.html              # Main recommendation interface
│       └── pipeline.html           # Pipeline management dashboard
│
├── 🎨 Assets
│   ├── images/                     # 105+ game images (PNG format)
│   │   ├── footy.png, studs.png   # Football games
│   │   ├── IPL.png, MI.png        # Cricket games
│   │   └── ... (100+ more images)
│   └── table_logger.py            # Formatted console output utility
│
└── 📄 Documentation
    ├── README.md                   # This comprehensive guide
    └── SECURITY.md                 # Security considerations
```

---

## 🌐 Web Interface

### Main Recommendation Interface (`/`)

**Features:**
- **👤 User Selection**: Dropdown populated from DynamoDB users
- **📊 Player Profile**: Displays gaming statistics, preferences, location
- **🎯 Categorized Recommendations**: 
  - Most Played Sport games
  - Favorite Sport games  
  - Location-based popular games
- **🎮 Gaming History**: Visual display of top 10 played games with images
- **🔍 3D Vector Visualization**: Interactive vector space representation
- **🏆 Sport-Specific Queries**: Dynamic loading of additional recommendations

**User Experience Flow:**
```
Select Player → View Profile → See Recommendations → Explore Similar Games → Get More Suggestions
```

### Pipeline Management Interface (`/pipeline`)

**Features:**
- **⚙️ Configuration Panel**: Set records count, players, project name, AWS region
- **📈 Real-time Monitoring**: Live pipeline status with progress bars
- **📝 Log Streaming**: Real-time execution logs with timestamps
- **🔗 Resource Management**: View created AWS resources with ARNs
- **🧹 Cleanup Tools**: Safe resource deletion with confirmations
- **💾 Status Persistence**: Pipeline state saved across browser sessions

**Pipeline Monitoring:**
```
Configuration → Data Generation → DynamoDB → Vectors → S3 Tables → Complete
     ↓              ↓              ↓         ↓         ↓          ↓
   Setup         Processing      Loading   AI Gen    Analytics  Ready
```

---

## 🤖 How Recommendations Work

### Multi-Strategy Recommendation Engine

#### 1. **User Profile Analysis**
```python
# Analyzes user gaming history
player_summary = {
    'most_played_sport': 'Football',      # Highest game count
    'favorite_sport': 'Cricket',          # User preference
    'location': 'Mumbai',                 # Geographic data
    'total_games': 150,                   # Activity level
    'sport_distribution': [               # Playing patterns
        ('Football', 45), ('Cricket', 38), ('Basketball', 25)
    ]
}
```

#### 2. **AI Embedding Generation**
```python
# Creates semantic vectors using Bedrock Titan
query_text = f"{game_name} is a {sport_category} sport game that is exciting and engaging"
embedding = bedrock.invoke_model(
    modelId="amazon.titan-embed-text-v2:0",
    body=json.dumps({"inputText": query_text})
)
# Results in 128-dimensional vector representing game characteristics
```

#### 3. **Vector Similarity Search**
```python
# Finds similar games using cosine similarity
results = s3vectors.query_vectors(
    vectorBucketName=bucket_name,
    indexName=index_name,
    queryVector={"float32": user_embedding},
    topK=10,                              # Top 10 similar games
    filter={"category": sport_category}   # Optional sport filtering
)
```

#### 4. **Multi-Strategy Filtering**

**Strategy 1: Most Played Sport**
- Finds games similar to user's most frequently played sport category
- Excludes already played games
- Ranks by similarity score

**Strategy 2: Favorite Sport**  
- Recommends games from user's stated favorite sport
- Uses different embedding strategy for preference matching
- Considers user's explicit preferences

**Strategy 3: Location-Based**
- Suggests games popular in user's geographic region
- Cross-references location data with game popularity
- Provides cultural relevance

**Strategy 4: Cross-Sport Discovery**
- Finds games from different sports with similar characteristics
- Enables sport category exploration
- Broadens user's gaming experience

#### 5. **Recommendation Scoring**
```python
final_score = (
    similarity_score * 0.4 +           # Vector similarity weight
    category_match * 0.3 +             # Sport category bonus
    popularity_score * 0.2 +           # Game popularity factor
    location_relevance * 0.1           # Geographic relevance
)
```

### Example Recommendation Flow

```
User: "John" (plays Football 60%, Cricket 30%, Basketball 10%)
                                ↓
Query: "Football games similar to footy and studs"
                                ↓
Bedrock: Generates 128-dim embedding for query
                                ↓
S3 Vectors: Finds top 10 similar games (cosine similarity)
                                ↓
Filter: Removes already played games (footy, studs)
                                ↓
Results: [shins, soccerbros, 5v5, footballrecs, streetfootball]
                                ↓
UI: Displays with images, similarity scores, and explanations
```

---

## ⚙️ Configuration Options

### Pipeline Configuration

```python
config = {
    "num_records": 5000,              # Total game records to generate
    "num_players": 50,                # Number of unique players
    "project_name": "recommender",    # AWS resource naming prefix
    "region": "us-east-1",           # AWS region for all resources
    "resources": {                    # Auto-generated resource names
        "s3_bucket": "personlisationdemos3recommender2508134793",
        "dynamodb_table": "personlisationdemodynamorecommender2508134793",
        "s3_vector_bucket": "personlisationdemos3vectorrecommender2508134793",
        "s3_vector_index": "personlisationdemoindexrecommender2508134793",
        # ... more resources
    }
}
```

### Customization Options

**Data Generation:**
- Record count: 10 - 100,000 records
- Player count: 5 - 500 unique players  
- Sport distribution: Configurable per category
- Game result ratios: Win/loss percentages

**Vector Configuration:**
- Embedding dimensions: 128 (optimized for S3 Vectors)
- Similarity metric: Cosine distance
- Batch size: 500 vectors per ingestion batch
- TopK results: 1-30 similar games

**Web Interface:**
- Port configuration: Default 8081 (local), 80 (EC2)
- Image serving: Direct S3 integration
- Real-time updates: 2-second polling interval
- Log retention: Last 50 log entries

---

## 🧹 Resource Management

### Created AWS Resources

The system creates the following resources with unique naming:

```
📁 S3 Buckets:
├── personlisationdemos3{project}{suffix}        # Main data storage
├── personlisationdemos3vector{project}{suffix}  # Vector storage
└── personlisationdemos3table{project}{suffix}   # Analytics storage

🗄️ DynamoDB:
└── personlisationdemodynamo{project}{suffix}    # User gaming history

🧠 S3 Vectors:
├── Vector Bucket: (same as S3 vector bucket)
└── Vector Index: personlisationdemoindex{project}{suffix}

⚙️ Glue Resources:
├── ETL Job: personlisationdemo-{project}-glue-{suffix}
└── IAM Role: personlisationdemo{project}-glue-role

📊 S3 Tables:
├── Database: personlisationdemo{project}db{suffix}
└── Table: personlisationdemo{project}table{suffix}
```

### Resource Cleanup

**Automated Cleanup:**
```bash
python3 cleanup.py
```

**Manual Cleanup via Web Interface:**
1. Go to http://localhost:8081/pipeline
2. Click "🧹 Cleanup Resources"
3. Confirm each resource deletion
4. Monitor cleanup progress

**What Gets Deleted:[Please double check resources that are deleted]**
- All S3 buckets created as part of the demo and contents
- DynamoDB tables created as part of the demo
- S3 Vector buckets and indexes created as part of the demo
- Glue ETL jobs created as part of the demo
- IAM roles and policies created as part of the demo
- S3 Tables databases and tables created as part of the demo

---

## 🔍 Technical Deep Dive

### Data Models

**DynamoDB Schema:**
```python
{
    "pk": "user_id#game_name",           # Partition key
    "sk": "timestamp#unique_suffix",     # Sort key  
    "user_id": "John Smith",
    "game_name": "footy",
    "category": "Football",
    "game_result": "won",
    "deposit_amount": 150.50,
    "amount_won": 225.75,
    "location": "Mumbai",
    "timestamp": "2024-01-15 14:30:22"
}
```

**Vector Data Structure:**
```python
{
    "key": "footy_Football",             # Unique identifier
    "data": {"float32": [0.1, 0.2, ...] }, # 128-dimensional embedding
    "metadata": {
        "game_name": "footy",
        "category": "Football", 
        "user_id": "sample_user",
        "location": "Mumbai"
    }
}
```

### Performance Optimizations

**Vector Search:**
- 128-dimensional embeddings (optimized for S3 Vectors)
- Cosine similarity for semantic matching
- Batch ingestion (500 vectors per batch)
- Metadata filtering for category-specific searches

**Database Operations:**
- DynamoDB batch writes (25 items per batch)
- Composite keys for efficient querying
- Scan operations with pagination
- Connection pooling for web requests

**Web Application:**
- Asynchronous JavaScript for real-time updates
- Image lazy loading and error handling
- Client-side caching for user data
- Progressive enhancement for 3D visualizations

### Security Considerations

**IAM Permissions:**
- Least privilege access for all services
- Service-specific roles (Glue, Lambda, etc.)
- Cross-service permissions only where needed
- Temporary credentials for client applications

**Data Protection:**
- No real user data (synthetic generation only)
- Placeholder credit card numbers
- Generic location data
- Development-only HTTP (not HTTPS)

**Network Security:**
- Security group modifications documented
- Port access limited to application needs
- EC2 instance isolation
- VPC-based resource deployment

### Monitoring & Logging

**CloudWatch Integration:**
- Glue job execution logs
- DynamoDB operation metrics
- S3 access patterns
- Application error tracking

**Application Logging:**
- Real-time pipeline status updates
- Detailed error messages with timestamps
- Progress tracking for long-running operations
- User interaction analytics

---

## 🎯 Use Cases & Applications

### Educational Purposes
- **Machine Learning Concepts**: Vector embeddings, similarity search, recommendation systems
- **AWS Service Integration**: Multi-service architecture, IAM, data pipelines
- **Web Development**: Flask applications, real-time updates, data visualization

### Business Applications
- **E-commerce Recommendations**: Product similarity and user preference matching
- **Content Discovery**: Media, articles, or entertainment recommendations
- **Gaming Platforms**: Game suggestions based on user behavior
- **Sports Analytics**: Player performance analysis and team recommendations

### Technical Demonstrations
- **AI/ML Workflows**: End-to-end machine learning pipeline
- **Cloud Architecture**: Scalable, serverless application design
- **Data Engineering**: ETL processes, data transformation, analytics
- **Full-Stack Development**: Backend APIs, frontend interfaces, database design

---
*This project demonstrates the power of combining AI/ML services to create intelligent, user-focused applications.*