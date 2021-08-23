import ast
import codecs
import os
import re
from setuptools import setup, find_packages


def read_file(path):
    with codecs.open(path, 'rb', 'utf-8') as f:
        return f.read()


_version_re = re.compile(r'__version__\s+=\s+(.*)')
_source_dir = os.path.split(os.path.abspath(__file__))[0]
version = str(ast.literal_eval(_version_re.search(
    read_file(os.path.join(_source_dir, 'quant_tradesys_utils/__init__.py'))).group(1)))

requirements_list = list(filter(
    lambda v: v and not v.startswith('#'),
    (s.strip() for s in read_file(
        os.path.join(_source_dir, 'requirements.txt')).split('\n'))
))
dependency_links = [s for s in requirements_list if s.startswith('git+')]
install_requires = [s for s in requirements_list if not s.startswith('git+')]


if __name__ == '__main__':
    setup(
        name='Quant-TradeSys Utils',
        version=version,
        url='http://192.168.0.10:12080/ipwx/quant-tradesys-utils/',
        author='Haowen Xu',
        author_email='haowen.xu@outlook.com',
        description='',
        long_description=__doc__,
        packages=find_packages(
            '.', include=['quant_tradesys_utils', 'quant_tradesys_utils.*']),
        include_package_data=True,
        zip_safe=False,
        platforms='any',
        install_requires=install_requires,
        dependency_links=dependency_links,
    )
