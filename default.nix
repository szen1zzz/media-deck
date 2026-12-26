{ pkgs ? import <nixpkgs> {} }:
pkgs.python3Packages.buildPythonApplication {
  pname = "media-deck";
  version = "0.1.0";
  pyproject = true;
  src = pkgs.lib.cleanSource ./.;
  build-system = [ pkgs.python3Packages.setuptools ];
  dependencies = with pkgs.python3Packages; [ pyside6 dbus-python python-xlib ];
  nativeBuildInputs = [ pkgs.makeWrapper ];
  doCheck = true;
  checkPhase = "python -m unittest discover -s tests -v";
  postFixup = ''wrapProgram "$out/bin/media-deck" --prefix PATH : "${pkgs.lib.makeBinPath []}"'';
  meta = { license = pkgs.lib.licenses.mit; platforms = pkgs.lib.platforms.linux; mainProgram = "media-deck"; };
}
