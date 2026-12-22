"""Only create a new private repository. Never upload into an existing repository."""
from huggingface_hub import HfApi
from pathlib import Path
import hashlib,json
api=HfApi(endpoint='https://huggingface.co',token=True)
account=api.whoami()['name']
repo=account+'/dentalguard-panoramic-detector'
folder=Path(__file__).resolve().parent/'private_model'
files=['README.md','config.json','model.safetensors','predict.py']
expected={'README.md': '502276929fda7e136c6800b70dca116f0670ad5cdceaa5d8b414905d412389ab', 'predict.py': '0e4fe6cce2c4d7ea269363d0e907eaa8b4991b5cef60d1c0a41cc23e238123f9', 'config.json': 'eb359b20eefcdf26efc32412fce443d92b20abc6367254a4c273d93f8ba2184d', 'model.safetensors': 'f22178a31d566e6cbeae7115d6cfcb02dadbf05c7e28c76d0606e70ef4835cf6'}
for f in files:
    p=folder/f
    if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected[f]:
        raise RuntimeError('Release files differ from the verified export')
api.create_repo(repo,repo_type='model',private=True,exist_ok=False)
if api.model_info(repo).private is not True:raise RuntimeError('Repository is not private')
api.upload_folder(repo_id=repo,folder_path=str(folder),allow_patterns=files,commit_message='Add research detector and local inference')
info=api.model_info(repo,files_metadata=True)
assert info.private and {f.rfilename for f in info.siblings}<=set(files+['.gitattributes'])
assert set(files).issubset({f.rfilename for f in info.siblings})
print('Verified private repository',info.id,info.sha)

