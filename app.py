import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv
import requests
import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from io import BytesIO

def ai_clean_data(df, api_key):
    """Use AI to intelligently clean and enhance data"""
    
    # Work on a sample if dataset is large
    sample_size = min(100, len(df))
    df_sample = df.head(sample_size).copy()
    
    for idx, row in df_sample.iterrows():
        # Check if row needs AI enhancement
        needs_enhancement = False
        
        for col in df_sample.columns:
            if pd.isna(row[col]) or row[col] == 'Unknown' or row[col] == '':
                needs_enhancement = True
                break
        
        if needs_enhancement:
            # Prepare prompt for AI
            row_data = row.to_dict()
            
            prompt = f"""
You are a data cleaning assistant. Analyze this data row and intelligently fill any missing or incomplete values.

Current data: {json.dumps(row_data)}

Instructions:
1. Look at the existing values to understand the context
2. Fill missing values based on logical deduction
3. Keep the same data format
4. Return ONLY a JSON object with the corrected values
5. Do not add new fields, only fill existing ones

Return the corrected row as valid JSON.
"""
            
            url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={api_key}"
            
            payload = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            
            try:
                response = requests.post(url, json=payload, timeout=10)
                
                if response.status_code == 200:
                    result = response.json()["candidates"][0]["content"]["parts"][0]["text"]
                    
                    # Extract JSON from response
                    result = result.strip()
                    if result.startswith("```json"):
                        result = result[7:]
                    if result.endswith("```"):
                        result = result[:-3]
                    
                    corrected_data = json.loads(result.strip())
                    
                    # Update the dataframe
                    for key, value in corrected_data.items():
                        if key in df_sample.columns:
                            df_sample.at[idx, key] = value
            
            except Exception as e:
                st.warning(f"AI enhancement skipped for row {idx}: {str(e)}")
                continue
    
    # Update original dataframe with enhanced sample
    for col in df_sample.columns:
        df.loc[df_sample.index, col] = df_sample[col]
    
    return df

def send_email_with_attachment_brevo(
    sender_email,
    smtp_key,
    smtp_server,
    smtp_port,
    recipient_email,
    subject,
    body,
    attachment_data,
    attachment_name
):
    """Send email with attachment using Brevo SMTP"""
    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg['Subject'] = subject
        
        # Add body
        msg.attach(MIMEText(body, 'html'))
        
        # Add attachment
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(attachment_data)
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename= {attachment_name}'
        )
        msg.attach(part)
        
        # Connect to SMTP server
        # Connect to SMTP server
        smtp_login = os.getenv("BREVO_SMTP_LOGIN", "a1ce62001@smtp-brevo.com")
        server = smtplib.SMTP(smtp_server, int(smtp_port))
        server.starttls()
        server.login(smtp_login, smtp_key)  
        
        # Send email
        text = msg.as_string()
        server.sendmail(sender_email, recipient_email, text)
        server.quit()
        
        return True, "Email sent successfully!"
    
    except Exception as e:
        return False, f"Error: {str(e)}"


def create_email_body(df, recipient_name="there"):
    """Create a nice HTML email body with data summary"""
    total_rows = len(df)
    total_cols = len(df.columns)
    missing_values = df.isnull().sum().sum()
    
    html = f"""
    <html>
        <head>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                }}
                .header {{
                    background-color: #4CAF50;
                    color: white;
                    padding: 20px;
                    text-align: center;
                }}
                .content {{
                    padding: 20px;
                }}
                .stats {{
                    background-color: #f4f4f4;
                    border-left: 4px solid #4CAF50;
                    padding: 15px;
                    margin: 20px 0;
                }}
                .footer {{
                    background-color: #f4f4f4;
                    padding: 10px;
                    text-align: center;
                    font-size: 12px;
                    color: #666;
                }}
                table {{
                    border-collapse: collapse;
                    width: 100%;
                    margin: 20px 0;
                }}
                th, td {{
                    border: 1px solid #ddd;
                    padding: 12px;
                    text-align: left;
                }}
                th {{
                    background-color: #4CAF50;
                    color: white;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🤖 Data Cleaning Report</h1>
            </div>
            
            <div class="content">
                <p>Hi {recipient_name},</p>
                
                <p>Your data has been successfully cleaned and processed by our AI agent! 🎉</p>
                
                <div class="stats">
                    <h3>📊 Data Summary:</h3>
                    <ul>
                        <li><strong>Total Rows:</strong> {total_rows}</li>
                        <li><strong>Total Columns:</strong> {total_cols}</li>
                        <li><strong>Missing Values:</strong> {missing_values}</li>
                        <li><strong>Data Quality:</strong> {'Excellent ✅' if missing_values == 0 else 'Good 👍'}</li>
                    </ul>
                </div>
                
                <h3>📋 Preview (First 5 Rows):</h3>
                {df.head().to_html(index=False)}
                
                <p>The complete cleaned dataset is attached to this email.</p>
                
                <p>Best regards,<br>
                <strong>Data Entry Agent 🤖</strong></p>
            </div>
            
            <div class="footer">
                <p>This is an automated email from your Data Entry Automation Agent</p>
            </div>
        </body>
    </html>
    """
    
    return html

# Load environment variables
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

# Page config
st.set_page_config(page_title="Data Entry Agent", page_icon="🤖", layout="wide")

st.title("🤖 Data Entry Automation Agent")
st.markdown("Upload messy data → Agent cleans it → Download clean data")

# Sidebar for settings
with st.sidebar:
    st.header("⚙️ Settings")
    st.info("This agent will automatically clean and process your data")

# Main area
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📤 Upload Data", 
    "🧹 Clean Data", 
    "📥 Download", 
    "📝 Auto-Fill Forms",
    "📧 Email Data"
])

with tab1:
    st.subheader("Upload Your Data File")
    uploaded_file = st.file_uploader(
        "Upload CSV or Excel file",
        type=['csv', 'xlsx', 'xls'],
        help="Upload a file with messy or incomplete data"
    )
    
    if uploaded_file:
        st.success("✅ File uploaded successfully!")
        
        # Read the file
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        
        # Store in session state
        st.session_state['original_df'] = df
        
        st.write("### Preview of Uploaded Data")
        st.dataframe(df.head(10))
        
        st.write("### Data Info")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Rows", len(df))
        with col2:
            st.metric("Total Columns", len(df.columns))
        with col3:
            st.metric("Missing Values", df.isnull().sum().sum())
with tab2:
    if 'original_df' not in st.session_state:
        st.warning("⚠️ Please upload a file first in the 'Upload Data' tab")
    else:
        df = st.session_state['original_df'].copy()
        
        st.subheader("🔍 Data Quality Analysis")
        
        # Analyze data quality
        st.write("### Issues Detected")
        
        issues = []
        
        # Check for missing values
        missing = df.isnull().sum()
        if missing.sum() > 0:
            st.warning(f"⚠️ Found {missing.sum()} missing values across columns")
            for col in missing[missing > 0].index:
                issues.append({
                    'Column': col,
                    'Issue': 'Missing Values',
                    'Count': missing[col]
                })
        
        # Check for duplicates
        duplicates = df.duplicated().sum()
        if duplicates > 0:
            st.warning(f"⚠️ Found {duplicates} duplicate rows")
            issues.append({
                'Column': 'All',
                'Issue': 'Duplicate Rows',
                'Count': duplicates
            })
        
        # Check for data type issues
        for col in df.columns:
            if df[col].dtype == 'object':
                # Check if it should be numeric
                try:
                    pd.to_numeric(df[col], errors='raise')
                except:
                    pass
        
        # Display issues
        if issues:
            issues_df = pd.DataFrame(issues)
            st.dataframe(issues_df, use_container_width=True)
        else:
            st.success("✅ No major issues detected!")
        
        st.markdown("---")
        
        # Cleaning options
        st.subheader("🧹 Select Cleaning Operations")
        
        col1, col2 = st.columns(2)
        
        with col1:
            remove_duplicates = st.checkbox("Remove duplicate rows", value=True)
            fill_missing = st.checkbox("Fill missing values", value=True)
            standardize_text = st.checkbox("Standardize text (trim, capitalize)", value=True)
            remove_special_chars = st.checkbox("Remove special characters", value=False)
        
        with col2:
            validate_emails = st.checkbox("Validate email addresses", value=False)
            validate_phones = st.checkbox("Format phone numbers", value=False)
            fix_dates = st.checkbox("Fix date formats", value=False)
            ai_smart_fill = st.checkbox("🤖 AI Smart Fill (uses Gemini)", value=True)
        
        if st.button("🚀 Start Cleaning", type="primary"):
            with st.spinner("🤖 Agent is cleaning your data..."):
                cleaned_df = df.copy()
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Step 1: Remove duplicates
                if remove_duplicates:
                    status_text.text("Removing duplicates...")
                    before = len(cleaned_df)
                    cleaned_df = cleaned_df.drop_duplicates()
                    after = len(cleaned_df)
                    st.info(f"✅ Removed {before - after} duplicate rows")
                    progress_bar.progress(20)
                
                # Step 2: Fill missing values
                if fill_missing:
                    status_text.text("Filling missing values...")
                    for col in cleaned_df.columns:
                        if cleaned_df[col].isnull().any():
                            if cleaned_df[col].dtype in ['int64', 'float64']:
                                # Fill numeric with median
                                cleaned_df[col].fillna(cleaned_df[col].median(), inplace=True)
                            else:
                                # Fill text with mode or 'Unknown'
                                mode_val = cleaned_df[col].mode()
                                if len(mode_val) > 0:
                                    cleaned_df[col].fillna(mode_val[0], inplace=True)
                                else:
                                    cleaned_df[col].fillna('Unknown', inplace=True)
                    st.info("✅ Filled missing values")
                    progress_bar.progress(40)
                
                # Step 3: Standardize text
                if standardize_text:
                    status_text.text("Standardizing text...")
                    for col in cleaned_df.columns:
                        if cleaned_df[col].dtype == 'object':
                            cleaned_df[col] = cleaned_df[col].str.strip()
                            cleaned_df[col] = cleaned_df[col].str.title()
                    st.info("✅ Standardized text formatting")
                    progress_bar.progress(60)
                
                # Step 4: AI Smart Fill (most powerful!)
                if ai_smart_fill and API_KEY:
                    status_text.text("🤖 AI is analyzing and improving data...")
                    cleaned_df = ai_clean_data(cleaned_df, API_KEY)
                    st.info("✅ AI enhanced data quality")
                    progress_bar.progress(100)
                
                # Store cleaned data
                st.session_state['cleaned_df'] = cleaned_df
                
                status_text.text("✅ Cleaning complete!")
                
                # Show before/after comparison
                st.success("🎉 Data Cleaning Complete!")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.write("### Before")
                    st.dataframe(df.head(), use_container_width=True)
                with col2:
                    st.write("### After")
                    st.dataframe(cleaned_df.head(), use_container_width=True)
with tab3:
    if 'cleaned_df' not in st.session_state:
        st.warning("⚠️ Please clean your data first in the 'Clean Data' tab")
    else:
        cleaned_df = st.session_state['cleaned_df']
        
        st.subheader("📥 Download Cleaned Data")
        
        st.write("### Cleaned Data Preview")
        st.dataframe(cleaned_df, use_container_width=True)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Rows", len(cleaned_df))
        with col2:
            st.metric("Total Columns", len(cleaned_df.columns))
        with col3:
            st.metric("Missing Values", cleaned_df.isnull().sum().sum())
        
        st.markdown("---")
        
        # Export options
        st.write("### Export Options")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # CSV Download
            csv = cleaned_df.to_csv(index=False)
            st.download_button(
                label="📄 Download as CSV",
                data=csv,
                file_name="cleaned_data.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        with col2:
            # Excel Download
            from io import BytesIO
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                cleaned_df.to_excel(writer, index=False, sheet_name='Cleaned Data')
            
            st.download_button(
                label="📊 Download as Excel",
                data=buffer.getvalue(),
                file_name="cleaned_data.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

# Tab 4: Auto-Fill Forms
with tab4:
    st.subheader("📝 Auto-Fill Form Template")
    
    if 'cleaned_df' not in st.session_state:
        st.warning("⚠️ Please clean your data first in the 'Clean Data' tab")
    else:
        df = st.session_state['cleaned_df']
        
        st.write("### Select a row to auto-fill the form")
        
        # Show a preview of all data
        st.dataframe(df, use_container_width=True)
        
        # Select which row to use
        row_num = st.selectbox(
            "Choose row number to auto-fill:",
            range(len(df)),
            format_func=lambda x: f"Row {x+1}: {df.iloc[x].get('Name', 'N/A')}"
        )
        
        selected_row = df.iloc[row_num]
        
        st.markdown("---")
        st.write("### 📋 Form Preview (Auto-Filled)")
        
        # Create the form
        with st.form("auto_fill_form"):
            st.info(f"Data from Row {row_num + 1} has been automatically filled below")
            
            form_data = {}
            
            # Create input fields for each column
            cols = st.columns(2)
            for i, col in enumerate(df.columns):
                with cols[i % 2]:
                    # Auto-fill with data from selected row
                    value = selected_row[col]
                    
                    # Convert to string and handle NaN
                    if pd.isna(value):
                        value = ""
                    else:
                        value = str(value)
                    
                    form_data[col] = st.text_input(
                        col,
                        value=value,
                        key=f"form_{col}"
                    )
            
            st.markdown("---")
            
            # Form buttons
            col1, col2, col3 = st.columns(3)
            
            with col1:
                submitted = st.form_submit_button("✅ Submit Form", type="primary", use_container_width=True)
            with col2:
                st.form_submit_button("🔄 Reset", use_container_width=True)
            with col3:
                st.form_submit_button("❌ Cancel", use_container_width=True)
            
            if submitted:
                st.success("✅ Form submitted successfully!")
                
                # Show submitted data
                st.write("### Submitted Data:")
                st.json(form_data)
                
                # Option to save submission
                st.download_button(
                    "📥 Download Submission",
                    json.dumps(form_data, indent=2),
                    file_name=f"form_submission_row_{row_num+1}.json",
                    mime="application/json"
                )

# Tab 5: Email Integration
with tab5:
    st.subheader("📧 Email Cleaned Data")
    
    if 'cleaned_df' not in st.session_state:
        st.warning("⚠️ Please clean your data first in the 'Clean Data' tab")
    else:
        df = st.session_state['cleaned_df']
        
        st.info("Send your cleaned data directly via email")
        
        # Load email credentials from .env
        sender_email = os.getenv("BREVO_EMAIL")
        smtp_key = os.getenv("BREVO_SMTP_KEY")
        smtp_server = os.getenv("BREVO_SMTP_SERVER", "smtp-relay.brevo.com")
        smtp_port = os.getenv("BREVO_SMTP_PORT", "587")
        
        if not sender_email or not smtp_key:
            st.error("❌ Email credentials not found in .env file!")
            st.code("""
Add these to your .env file:
BREVO_EMAIL=your_email@gmail.com
BREVO_SMTP_KEY=your_smtp_key_here
BREVO_SMTP_SERVER=smtp-relay.brevo.com
BREVO_SMTP_PORT=587
            """)
        else:
            st.success(f"✅ Sending from: {sender_email}")
            
            # Email form
            with st.form("email_form"):
                st.write("### Email Details")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    recipient_email = st.text_input(
                        "Recipient Email *",
                        placeholder="recipient@example.com"
                    )
                    
                    recipient_name = st.text_input(
                        "Recipient Name",
                        placeholder="John Doe",
                        value="there"
                    )
                
                with col2:
                    email_subject = st.text_input(
                        "Email Subject *",
                        value="Your Cleaned Data is Ready! 🎉"
                    )
                    
                    file_format = st.selectbox(
                        "File Format",
                        ["CSV", "Excel"],
                        index=0
                    )
                
                # Custom message
                custom_message = st.text_area(
                    "Additional Message (Optional)",
                    placeholder="Add any custom message here...",
                    height=100
                )
                
                # Preview
                with st.expander("📋 Preview Email"):
                    st.write("**To:**", recipient_email if recipient_email else "Not specified")
                    st.write("**Subject:**", email_subject)
                    st.write("**Attachment:**", f"cleaned_data.{file_format.lower()}")
                    st.write("**Data Preview:**")
                    st.dataframe(df.head(3), use_container_width=True)
                
                # Send button
                submitted = st.form_submit_button(
                    "📤 Send Email",
                    type="primary",
                    use_container_width=True
                )
                
                if submitted:
                    if not recipient_email:
                        st.error("❌ Please enter recipient email!")
                    elif '@' not in recipient_email:
                        st.error("❌ Invalid email address!")
                    else:
                        with st.spinner("📧 Sending email..."):
                            # Create email body
                            body = create_email_body(df, recipient_name)
                            
                            # Add custom message if provided
                            if custom_message:
                                body = body.replace(
                                    "The complete cleaned dataset",
                                    f"<p><em>{custom_message}</em></p><p>The complete cleaned dataset"
                                )
                            
                            # Prepare attachment
                            if file_format == "CSV":
                                attachment_data = df.to_csv(index=False).encode()
                                attachment_name = "cleaned_data.csv"
                            else:
                                buffer = BytesIO()
                                with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                                    df.to_excel(writer, index=False, sheet_name='Cleaned Data')
                                attachment_data = buffer.getvalue()
                                attachment_name = "cleaned_data.xlsx"
                            
                            # Send email
                            success, message = send_email_with_attachment_brevo(
                                sender_email,
                                smtp_key,
                                smtp_server,
                                smtp_port,
                                recipient_email,
                                email_subject,
                                body,
                                attachment_data,
                                attachment_name
                            )
                            
                            if success:
                                st.success(f"✅ {message}")
                                st.balloons()
                                
                                # Log the sent email
                                st.write("### 📬 Email Sent!")
                                st.write(f"**To:** {recipient_email}")
                                st.write(f"**Subject:** {email_subject}")
                                st.write(f"**Attachment:** {attachment_name}")
                            else:
                                st.error(f"❌ {message}")
                                st.write("**Troubleshooting:**")
                                st.write("1. Check your Brevo SMTP key in .env file")
                                st.write("2. Make sure the email is correct")
                                st.write("3. Check recipient email address")
            
            # Quick send section
            st.markdown("---")
            st.write("### ⚡ Quick Send")
            
            if st.button("📧 Send to Myself", use_container_width=True):
                with st.spinner("Sending..."):
                    body = create_email_body(df, "yourself")
                    attachment_data = df.to_csv(index=False).encode()
                    
                    success, message = send_email_with_attachment_brevo(
                        sender_email,
                        smtp_key,
                        smtp_server,
                        smtp_port,
                        sender_email,  # Send to yourself
                        "Your Cleaned Data (Self-Send) 📊",
                        body,
                        attachment_data,
                        "cleaned_data.csv"
                    )
                    
                    if success:
                        st.success("✅ Sent to yourself! Check your inbox.")
                    else:
                        st.error(f"❌ {message}")
