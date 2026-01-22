# Dynamic CSV System Documentation

This document explains how the Curamete Medical Assistant system dynamically adapts to CSV data changes without requiring any code modifications.

## System Architecture Overview

The system consists of three main components that work together to provide a dynamic, data-driven medical assistant:

1. **Backend Server** - Monitors and processes CSV data
2. **WebSocket Communication** - Real-time data updates to frontend
3. **Frontend Application** - Dynamically renders content based on CSV structure

## How Dynamic Adaptation Works

### 1. Automatic CSV Monitoring

The backend server uses file system monitoring to detect changes to CSV files:

```python
class CSVReloadHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.src_path.endswith('.csv'):
            # Trigger data reload when CSV files change
            asyncio.create_task(self.schedule_reload())
```

When any CSV file in the `backend/data/` directory is modified:
- The system automatically reloads all CSV data
- Connected clients are notified of the update via WebSocket
- The frontend dynamically adapts to the new data structure

### 2. Dynamic Data Processing

The backend processes CSV data without hardcoded field references:

```python
def process_query(query, data):
    # Dynamically detect symptom keywords from followups CSV
    symptom_keywords = []
    if "followups" in data:
        for row in data["followups"]:
            symptom_key = row.get("symptom_key", "")
            if symptom_key and symptom_key not in symptom_keywords:
                symptom_keywords.append(symptom_key)
```

This approach allows:
- Adding new symptoms without code changes
- Modifying field names without breaking the system
- Extending data with new fields that are automatically utilized

### 3. Real-time Frontend Updates

The frontend receives real-time notifications when CSV data changes:

```javascript
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'data_update') {
        // Update frontend with new CSV data
        setCsvData(data.data);
        setSessionData(prev => ({
            ...prev,
            all_csv_data: data.data
        }));
    }
};
```

### 4. Dynamic Content Rendering

The frontend dynamically renders content based on available CSV fields:

```javascript
// Dynamically display all available fields
Object.entries(disease).forEach(([key, value]) => {
    if (key !== 'disease_id' && key !== 'disease' && value) {
        response += `   ${key.replace(/_/g, ' ')}: ${value}\n`;
    }
});
```

This ensures:
- All CSV fields are displayed regardless of their names
- New fields automatically appear in the UI
- No UI updates are required for data structure changes

## CSV File Structure and Flexibility

### diseases.csv

The system works with any structure as long as required fields are present:

```csv
# Minimum required structure
disease_id,disease
flu,Influenza

# Extended structure with additional fields
disease_id,disease,keywords,key_symptoms,severity,contagious,notes
flu,Influenza,"fever,cough","fever,cough,headache",High,Yes,"Contagious viral illness"
```

### followups.csv

Question types can be extended without code changes:

```csv
# Standard types
type,options
text,
number,
yesno,
choice,"option1,option2,option3"

# Can be extended with new types
type,options
rating,"1,2,3,4,5"
date,
```

### decision_rules.csv

Scoring rules can be modified or extended:

```csv
# Basic structure
disease_id,condition_keywords,min_duration_days,score_weight
flu,"fever,cough",2,5

# Extended with additional criteria
disease_id,condition_keywords,min_duration_days,score_weight,age_factor,severity_modifier
flu,"fever,cough",2,5,1.2,0.8
```

## Implementation Details

### Backend Dynamic Processing

The backend uses generic algorithms that work with any CSV structure:

1. **Symptom Detection**:
   ```python
   # Dynamically build symptom list from CSV data
   symptom_keywords = []
   for row in data["followups"]:
       symptom_key = row.get("symptom_key", "")
       if symptom_key and symptom_key not in symptom_keywords:
           symptom_keywords.append(symptom_key)
   ```

2. **Data Search**:
   ```python
   # Search across all fields in all CSV rows
   for key, value in row.items():
       if value and query in str(value).lower():
           row_match = True
           break
   ```

3. **Decision Making**:
   ```python
   # Process decision rules dynamically
   for rule in sessionData.decisionRules:
       # Works with any rule structure
       for key, value in rule.items():
           # Apply rule logic generically
   ```

### Frontend Dynamic Rendering

The frontend uses generic rendering that adapts to any data structure:

1. **Message Formatting**:
   ```javascript
   // Format messages dynamically based on available fields
   Object.entries(row).forEach(([key, value]) => {
       if (key && value) {
           response += `   ${key.replace(/_/g, ' ')}: ${value}\n`;
       }
   });
   ```

2. **Disease Display**:
   ```javascript
   // Show all disease information dynamically
   Object.entries(diseaseInfo).forEach(([key, value]) => {
       if (key !== 'disease_id' && key !== 'disease' && value) {
           response += `**${key.replace(/_/g, ' ')}:** ${value}\n\n`;
       }
   });
   ```

3. **Table Rendering**:
   ```javascript
   // Create dynamic tables with any column structure
   const additionalHeaders = Object.keys(diseaseDetailsSample)
       .filter(key => key !== 'disease_id' && key !== 'disease')
       .map(key => key.replace(/_/g, ' '))
       .join(' | ');
   ```

## Benefits of the Dynamic System

1. **Zero Code Changes**: Modify CSV data without touching application code
2. **Real-time Updates**: Changes are reflected immediately while the system is running
3. **Extensibility**: Add new fields, symptoms, or rules without system modifications
4. **Flexibility**: Adapt to different medical domains or specializations
5. **Maintainability**: Data changes are isolated from code changes
6. **Scalability**: Handle any number of diseases, symptoms, or rules

## How to Extend the System

### Adding New Symptom Categories

1. Add new entries to `followups.csv`:
   ```csv
   symptom_key,q_order,q_id,question,field,type,options
   back_pain,1,duration_days,"How long have you had back pain?",duration_days,number,
   ```

2. Add related diseases to `diseases.csv`:
   ```csv
   disease_id,disease,keywords,key_symptoms
   herniated_disc,Herniated Disc,"back pain,numbness","back pain,numbness,tingling"
   ```

3. Add decision rules to `decision_rules.csv`:
   ```csv
   disease_id,condition_keywords,min_duration_days,score_weight
   herniated_disc,"back pain,numbness",7,6
   ```

### Adding New Question Types

1. Add new type to `followups.csv`:
   ```csv
   type,options
   slider,"1,10"
   ```

2. The frontend will automatically handle the new type (with potential UI enhancements)

### Adding New Decision Criteria

1. Add new fields to `decision_rules.csv`:
   ```csv
   disease_id,condition_keywords,min_duration_days,score_weight,age_limit,gender_factor
   flu,"fever,cough",2,5,65,1.3
   ```

2. Update decision logic in the backend to consider new fields

## Validation and Error Handling

The system includes validation to ensure data integrity:

1. **CSV Validation Script**: Validates file structure and data consistency
2. **Error Handling**: Gracefully handles missing or malformed data
3. **Fallback Mechanisms**: Provides default behavior when data is incomplete

## Performance Considerations

1. **Efficient Data Loading**: CSV data is loaded once and cached
2. **Smart Reloading**: Only reloads when files actually change
3. **Memory Management**: Efficiently manages data in both backend and frontend
4. **WebSocket Optimization**: Sends only updated data to connected clients

## Testing Dynamic Changes

To test the dynamic system:

1. **Modify diseases.csv**: Add a new disease and verify it appears in search results
2. **Modify followups.csv**: Add new questions and verify they're asked for relevant symptoms
3. **Modify decision_rules.csv**: Adjust scoring and verify diagnosis changes
4. **Add new fields**: Add custom fields and verify they appear in the UI

The system should adapt to all changes without requiring a restart or code modifications.