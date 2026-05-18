"""
Document model — uploaded health reports and ID documents for donors.

⚠️  IMPORTANT DISCLAIMER:
    Uploaded documents are for PRELIMINARY REVIEW ONLY.
    Final donor eligibility requires formal medical screening and testing
    by qualified healthcare professionals. This platform does not replace
    clinical donor assessment procedures.
"""
from datetime import datetime
from app.extensions import db

DOCUMENT_TYPES = ['health_report', 'id_proof', 'other']


class Document(db.Model):
    __tablename__ = 'documents'

    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('donor_profiles.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)        # Stored path/filename
    original_name = db.Column(db.String(255))                   # Original filename
    doc_type = db.Column(db.String(30), default='health_report')
    file_size = db.Column(db.Integer)                           # bytes
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Document donor={self.donor_id} {self.doc_type}: {self.original_name}>'
