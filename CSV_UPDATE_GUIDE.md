# CSV Update Guide

This guide explains how to update the CSV data files and how the system automatically adapts to changes without requiring code modifications.

## How the System Works

The Curamete system automatically detects changes to CSV files and adapts its behavior accordingly:

1. **Automatic Reload**: The backend server monitors the `backend/data/` directory for any changes to CSV files
2. **Real-time Updates**: When a CSV file is modified, the system automatically reloads the data
3. **Frontend Notification**: Connected clients are notified of data changes and update their behavior
4. **Dynamic Processing**: The system dynamically processes any CSV structure without hardcoded field names

## CSV File Structure

### diseases.csv
Contains information about medical conditions and diseases.

**Required Fields:**
- `disease_id`: Unique identifier for the disease
- `disease`: Human-readable name of the disease

**Optional Fields (can be any number of additional fields):**
- `keywords`: Comma-separated keywords for matching
- `key_symptoms`: Primary symptoms
- `notes`: Additional information
- Any other relevant fields

**Example:**
```csv
disease_id,disease,keywords,key_symptoms,notes
flu,Influenza (Flu),"fever,cough,body ache","fever,cough,body ache,headache","Contagious respiratory viral illness..."
```

### followups.csv
Contains follow-up questions for symptom assessment.

**Required Fields:**
- `symptom_key`: Links to a symptom (must match keywords in diseases.csv)
- `q_order`: Order of questions (numeric)
- `q_id`: Unique question identifier
- `question`: The question text
- `field`: Field name to store the answer
- `type`: Type of input (text, number, choice, yesno)
- `options`: Comma-separated options (for choice type)

**Example:**
```csv
symptom_key,q_order,q_id,question,field,type,options
fever,1,duration_days,"How many days have you had the fever?",duration_days,number,
fever,2,temperature,"What's the highest temperature (°C) you've measured?",temperature,number,
```

### decision_rules.csv
Contains rules for disease diagnosis scoring.

**Required Fields:**
- `disease_id`: Links to disease_id in diseases.csv
- `condition_keywords`: Comma-separated keywords that trigger this rule
- `min_duration_days`: Minimum duration required (numeric)
- `score_weight`: Weight for scoring (numeric)

**Example:**
```csv
disease_id,condition_keywords,min_duration_days,score_weight
flu,"fever,cough,body ache",2,5
flu,"fever,headache",1,3
```

## How to Update CSV Files

### 1. Adding New Diseases
1. Open `backend/data/diseases.csv`
2. Add a new row with a unique `disease_id`
3. Fill in the required and optional fields
4. Save the file - the system will automatically reload

### 2. Adding New Follow-up Questions
1. Open `backend/data/followups.csv`
2. Add a new row with:
   - `symptom_key` that matches a symptom
   - Unique `q_id`
   - Appropriate `q_order`
   - Question text and field information
3. Save the file - the system will automatically adapt

### 3. Adding New Decision Rules
1. Open `backend/data/decision_rules.csv`
2. Add a new row with:
   - `disease_id` that matches an existing disease
   - Relevant `condition_keywords`
   - Appropriate scoring parameters
3. Save the file - the system will automatically use the new rules

## Dynamic Field Handling

The system dynamically handles any field names in the CSV files:

1. **Frontend Display**: All fields in CSV rows are automatically displayed in the chat interface
2. **Search Functionality**: The system searches across all fields in all CSV files
3. **Decision Making**: Decision rules can reference any fields collected during the conversation
4. **No Code Changes**: Adding new fields to CSV files requires no code modifications

## Best Practices

1. **Consistent Naming**: Use consistent field names across related CSV files
2. **Unique Identifiers**: Ensure `disease_id` and `q_id` values are unique
3. **Backup Files**: Keep backups of working CSV files before making changes
4. **Test Changes**: After updating CSV files, test the system with sample queries
5. **Validation**: Ensure numeric fields contain only numbers

## Example Workflow

1. **Add a new disease** to diseases.csv:
   ```csv
   migraine,Migraine,"headache,light sensitivity,nausea","severe headache,nausea,photophobia,throbbing pain","Neurological condition causing intense, throbbing headaches..."
   ```

2. **Add follow-up questions** to followups.csv:
   ```csv
   headache,1,duration_hours,"How long have you had the headache (hours/days)?",duration_hours,number,
   headache,2,severity,"On scale 1-10, how severe is the headache?",severity,number,
   ```

3. **Add decision rules** to decision_rules.csv:
   ```csv
   migraine,"severe headache,nausea",1,5
   migraine,"light sensitivity,throbbing pain",1,4
   ```

4. **Result**: The system automatically incorporates the new disease, asks relevant questions, and uses the new decision rules for diagnosis - all without any code changes.

## Troubleshooting

If changes don't appear to take effect:

1. **Check File Format**: Ensure CSV files are properly formatted
2. **Verify Server Status**: Make sure the backend server is running
3. **Refresh Frontend**: Refresh the web page to establish a new connection
4. **Check Logs**: Look at backend console output for error messages
5. **Restart Server**: As a last resort, restart the backend server