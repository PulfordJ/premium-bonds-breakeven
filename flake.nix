{
  description = "Premium Bonds vs taxable savings: break-even interest rate analysis";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  inputs.flake-utils.url = "github:numtide/flake-utils";

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        python = pkgs.python3.withPackages (ps: with ps; [
          jupyter
          nbconvert
          nbformat
          ipykernel
          matplotlib
        ]);
      in {
        devShells.default = pkgs.mkShell { packages = [ python ]; };
      });
}
