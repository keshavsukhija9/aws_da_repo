import os
import boto3
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger(__name__)

class S3Manager:
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.bucket_name = os.getenv('S3_BUCKET_NAME', 'medicine-detector-bucket')

    def upload_file(self, file_obj, key, content_type='application/octet-stream'):
        """Upload file to S3"""
        try:
            self.s3_client.upload_fileobj(
                file_obj,
                self.bucket_name,
                key,
                ExtraArgs={'ContentType': content_type}
            )
            url = f"https://{self.bucket_name}.s3.amazonaws.com/{key}"
            return url
        except ClientError as e:
            logger.error(f"S3 upload failed: {e}")
            return None

def upload_scan_image(file_obj, scan_id, content_type='image/jpeg'):
    """Upload scan image to S3 with local fallback"""
    # Read the file data once to avoid file pointer issues
    file_obj.seek(0)
    file_data = file_obj.read()
    
    try:
        # Try S3 upload first
        s3_manager = S3Manager()
        key = f"scans/{scan_id}"
        
        # Create a new BytesIO object for S3 upload
        import io
        s3_file_obj = io.BytesIO(file_data)
        s3_url = s3_manager.upload_file(s3_file_obj, key, content_type)
        if s3_url:
            return s3_url
    except Exception as e:
        logger.error(f"S3 upload failed: {e}")
    
    # Fallback to local storage
    try:
        # Ensure static/qr directory exists
        qr_dir = os.path.join(os.path.dirname(__file__), 'static', 'qr')
        os.makedirs(qr_dir, exist_ok=True)
        
        # Save file locally using the already read data
        file_extension = '.png' if 'png' in content_type else '.jpg'
        local_filename = f"{scan_id}{file_extension}"
        local_path = os.path.join(qr_dir, local_filename)
        
        with open(local_path, 'wb') as f:
            f.write(file_data)
        
        # Return relative URL for Flask to serve
        return f"/static/qr/{local_filename}"
        
    except Exception as e:
        logger.error(f"Local fallback also failed: {e}")
        return None