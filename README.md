# CASAS Cloud-Based Learning Management System

## Project Overview
CASAS is a cloud-based Learning Management System (LMS) developed using Python Flask and deployed on Amazon Web Services (AWS).

The platform provides separate access for administrators, teachers and students.

## User Roles and Features

### Administrator
- Admin login
- Add and manage teachers
- View student performance

### Teacher
- Teacher login
- Create assignments
- View student submissions
- Evaluate submissions and award marks

### Student
- Student registration and login
- View available courses
- Enroll in Cloud Computing or Data Science
- Submit assignments using text or files
- View awarded marks

## AWS Services Used
- Amazon EC2 - Hosts the Flask application
- Amazon RDS (MySQL) - Stores application data
- Amazon S3 - Stores submitted assignment files
- Amazon VPC - Provides network isolation
- Application Load Balancer - Routes application traffic
- AWS IAM - Manages permissions and roles
- Amazon CloudWatch - Monitors infrastructure

## Technologies
- Python
- Flask
- HTML and CSS
- MySQL
- Gunicorn
- Nginx
- Terraform
- Amazon Web Services

## Project Structure
- cloud-lms/ - Flask application and templates
- Terraform/ - AWS infrastructure as code
- Screenshots/ - Keep project screenshots outside the source repository unless selected for documentation

## Local Setup

1. Clone this repository.
2. Install Python 3.
3. Create and activate a virtual environment.
4. Install dependencies:

   pip install -r cloud-lms/requirements.txt

5. Configure the required environment variables for Flask, MySQL and AWS.
6. Configure the database and required tables.
7. Run the Flask application using its configured entry point.

## Terraform Setup

1. Install Terraform and configure AWS credentials.
2. Open the Terraform directory.
3. Create terraform.tfvars using terraform.tfvars.example.
4. Set a strong database password.
5. Run:

   terraform init
   terraform plan
   terraform apply

Review all infrastructure costs before deployment.

## Security Notes
- Never commit passwords, secret keys, PEM files, Terraform state files or real tfvars files.
- Use environment variables and IAM roles for credentials.
- The example Terraform variables file contains placeholders only.

## Project Purpose
This project demonstrates cloud infrastructure provisioning, web application deployment, database integration, object storage and role-based access in an AWS environment.
