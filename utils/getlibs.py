import pkg_resources

def get_dependencies(filename):
    with open(filename, 'r') as f:
        lines = f.readlines()
        requirements = []
        for line in lines:
            if line.startswith('import') or line.startswith('from'):
                package_name = line.split()[1].split('.')[0]
                requirements.append(package_name)
    return requirements

def generate_requirements_file(output_file='requirements.txt', script_file='app.py'):
    dependencies = get_dependencies(script_file)
    with open(output_file, 'w') as f:
        for package in dependencies:
            try:
                version = pkg_resources.get_distribution(package).version
                f.write(f"{package}=={version}\n")
            except pkg_resources.DistributionNotFound:
                pass


generate_requirements_file()
