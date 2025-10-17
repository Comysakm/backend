from flask import Blueprint

bp = Blueprint('models_api', __name__, url_prefix='/api/models')

from . import upload, update_version, get_model_info_by_id, download, generate_vtp, download_by_file_id, get_models_list
