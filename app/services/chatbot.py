"""
Rule-based FAQ chatbot for the Blood Donor Portal.

Answers common questions using keyword matching against a predefined Q&A bank.
Designed to be easily extensible — add new entries to QA_BANK to expand coverage.
Future: swap the match() function with an LLM API call without changing the interface.
"""
import re
from typing import Optional


# ─── Q&A Knowledge Base ───────────────────────────────────────────────────────
# Each entry: { 'keywords': [...], 'answer': '...' }
# Keywords are matched case-insensitively anywhere in the user's message.

QA_BANK = [
    {
        'keywords': ['can o+ donate', 'o positive donate', 'who can o+ donate'],
        'answer': '🩸 O+ donors can donate to: O+, A+, B+, and AB+ recipients.'
    },
    {
        'keywords': ['can o- donate', 'o negative donate', 'universal donor'],
        'answer': '🩸 O- is the <strong>universal donor</strong>! O- can donate to ALL blood types: O-, O+, A-, A+, B-, B+, AB-, AB+.'
    },
    {
        'keywords': ['ab+ receive', 'ab positive receive', 'universal recipient', 'who can donate to ab+'],
        'answer': '🩸 AB+ is the <strong>universal recipient</strong> — they can receive blood from ALL blood types.'
    },
    {
        'keywords': ['compatible', 'compatibility', 'blood match', 'which blood type'],
        'answer': ('🩸 Blood compatibility works like this:<br>'
                   '• <b>O-</b> → can donate to everyone (Universal Donor)<br>'
                   '• <b>AB+</b> → can receive from everyone (Universal Recipient)<br>'
                   '• Same group + Rh factor is always compatible.<br>'
                   'Use our <a href="/seeker/request/new">Request Blood</a> page to find matched donors automatically!')
    },
    {
        'keywords': ['register as donor', 'sign up donor', 'become a donor', 'how to register', 'join as donor'],
        'answer': ('📋 To register as a donor:<br>'
                   '1. Click <a href="/auth/signup">Sign Up</a><br>'
                   '2. Select <strong>Donor</strong> as your role<br>'
                   '3. Fill in your blood group, location, and health details<br>'
                   '4. Submit — our team will review your profile!')
    },
    {
        'keywords': ['request blood', 'how to request', 'need blood', 'create request', 'find blood'],
        'answer': ('🏥 To request blood:<br>'
                   '1. <a href="/auth/signup">Sign up</a> as a <strong>Seeker</strong> or <strong>Hospital</strong><br>'
                   '2. Go to your dashboard and click <strong>New Blood Request</strong><br>'
                   '3. Enter blood group, urgency level, and location<br>'
                   '4. Our system will automatically find and notify compatible nearby donors!')
    },
    {
        'keywords': ['sos', 'emergency', 'critical alert', 'urgent help', 'emergency blood'],
        'answer': ('🚨 For emergencies, use our <a href="/sos">SOS Page</a>:<br>'
                   '1. Click the red SOS button<br>'
                   '2. Allow location access<br>'
                   '3. Select the nearest hospital or blood bank on the map<br>'
                   '4. An immediate alert is sent to that center!')
    },
    {
        'keywords': ['eligible', 'eligibility', 'how often donate', '90 days', 'when can i donate again', 'how many times'],
        'answer': ('⏱️ Donor eligibility rules:<br>'
                   '• You must wait <strong>90 days (3 months)</strong> between donations<br>'
                   '• You should be in good health on the donation day<br>'
                   '• Age: typically 18–65 years<br>'
                   '• Weight: at least 50 kg<br>'
                   '<em>Note: Final eligibility is confirmed by medical staff at the time of donation.</em>')
    },
    {
        'keywords': ['upload report', 'health document', 'health report', 'medical document', 'upload'],
        'answer': ('📄 <strong>About Health Report Uploads:</strong><br>'
                   '• Donors can upload health reports from their profile page<br>'
                   '• Supported formats: PDF, PNG, JPG, DOCX (max 5 MB)<br>'
                   '⚠️ <em>Uploaded documents are for <strong>preliminary review only</strong> and do NOT constitute final medical clearance. Formal screening by qualified medical staff is required before donating.</em>')
    },
    {
        'keywords': ['nearest blood bank', 'find blood bank', 'blood bank near me', 'blood bank search'],
        'answer': ('🏦 To find nearby blood banks:<br>'
                   '• Visit our <a href="/inventory">Public Inventory</a> page<br>'
                   '• Search by your city or blood group<br>'
                   '• See real-time stock availability<br>'
                   '• Use the <a href="/sos">SOS page</a> to see blood banks on a live map!')
    },
    {
        'keywords': ['certificate', 'milestone', 'reward', 'donation certificate'],
        'answer': '🏆 After every <strong>3 confirmed donations</strong>, you can download a <strong>Donation Milestone Certificate</strong> from your donor dashboard. Thank you for your service!'
    },
    {
        'keywords': ['whatsapp', 'contact', 'call', 'phone'],
        'answer': '📞 You can reach hospitals/blood banks directly via the <strong>Call Now</strong> and <strong>WhatsApp</strong> buttons on their profile and the SOS page.'
    },
    {
        'keywords': ['language', 'telugu', 'hindi', 'english', 'translate'],
        'answer': '🌐 The portal supports <strong>English, Telugu (తెలుగు), and Hindi (हिन्दी)</strong>. Use the language switcher 🌐 in the top navigation bar to change the language.'
    },
    {
        'keywords': ['admin', 'report', 'analytics', 'statistics', 'dashboard admin'],
        'answer': '📊 Admins can view analytics, charts, and reports by logging in with an admin account and visiting the <strong>Admin Dashboard</strong>.'
    },
    {
        'keywords': ['inventory', 'stock', 'units available', 'blood stock'],
        'answer': '📦 Blood banks and hospitals maintain their inventory on their dashboards. You can view public stock on the <a href="/inventory">Inventory page</a>. Low-stock items are automatically flagged in red.'
    },
    {
        'keywords': ['hi', 'hello', 'hey', 'namaste', 'help'],
        'answer': '👋 Hello! I\'m the BloodConnect Assistant. I can help with:<br>• Blood compatibility questions<br>• How to register as a donor<br>• How to request blood<br>• SOS emergency guidance<br>• Health report uploads<br>Just ask me anything!'
    },
]

FALLBACK = ("🤔 I couldn't find a specific answer for that. "
            "Please try rephrasing, or visit our <a href='/help'>Help Page</a> "
            "for more information. You can also contact us directly.")


def get_chatbot_response(user_message: str) -> str:
    """
    Returns the best chatbot answer for a given user message.
    Uses keyword matching — case-insensitive.

    Args:
        user_message: Raw text from the user.

    Returns:
        HTML string with the answer.
    """
    if not user_message or not user_message.strip():
        return FALLBACK

    msg_lower = user_message.lower().strip()

    for entry in QA_BANK:
        for keyword in entry['keywords']:
            if keyword.lower() in msg_lower:
                return entry['answer']

    # Secondary pass: partial word matching for single important words
    important_words = {
        'donor': 3, 'seeker': 5, 'emergency': 6, 'sos': 6,
        'eligib': 7, 'compatib': 3, 'register': 4, 'request': 5,
        'inventory': 14, 'bank': 9, 'certificate': 10,
    }
    for word, qa_idx in important_words.items():
        if word in msg_lower and qa_idx < len(QA_BANK):
            return QA_BANK[qa_idx]['answer']

    return FALLBACK
