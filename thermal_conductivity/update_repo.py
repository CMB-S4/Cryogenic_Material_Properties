"""
Author : Henry Nachman
This file cycles through every folder in the lib directory and updates the material pickle files.
If a material has a parent, it also copies any raw data files to the parent folder.
Then updates the parent accordingly.

This script fits data if it hasn't been fit yet, or if force_update=True is passed to the Material class.
This is useful if new data has been added to a material or if the fit function has changed.

This script also creates a plethora of plots, and compilation files for each material.
"""

import os
import shutil
import pickle
from material_class import Material
import numpy as np
import matplotlib.pyplot as plt
import argparse
from datetime import datetime as dt

from tc_utils import mat_to_csv, fits_to_df
from fit_types import Nppoly
from tqdm import tqdm

this_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(this_dir)


def main(mat_list=None):
    lib_folder = os.path.join(this_dir, "lib")
    # If no material list is provided, update all materials in the lib folder
    if mat_list is None:
        mat_list = [
            d
            for d in os.listdir(lib_folder)
            if os.path.isdir(os.path.join(lib_folder, d))
        ]
        # Add the devices
        devices = [
            os.path.join("Devices", d)
            for d in os.listdir(os.path.join(lib_folder, "Devices"))
            if os.path.isdir(os.path.join(lib_folder, "Devices", d))
        ]
        mat_list = mat_list + devices
    parent_list = []
    # First pass: update all materials and copy raw data to parents
    for material in tqdm(
        mat_list,
        unit="mat",
        unit_scale=True,
        desc="Updating materials",
        leave=True,
        colour="blue",
        ascii=" >",
    ):
        print(mat_list, material, os.path.join(this_dir, "lib", material, "material.pkl"))
        try:
            # Search to see if there is already a Material Pickle file:
            # If it exists, assume we don't want to overwrite things that are already there
            if os.path.exists(os.path.join(this_dir, "lib", material, "material.pkl")):
                mat = Material(material, force_update=False)
            else:
                # If it doesn't exist, then do a force update
                # This is likely a new parent material and we want it to include the data
                print("\nforcing update")
                mat = Material(material, force_update=True)
            if mat.parent is not None and mat.parent not in parent_list:
                parent_list.append(mat.parent)
                mat_list.append(mat.parent)  # Ensure parent materials are also updated
            if len(mat.fits) != 0:
                # Plot the data
                if len(mat.data_classes) != 0:
                    mat.plot_data()
                    plt.savefig(os.path.join(mat.plot_folder, f"{mat.name}_data.png"), dpi=300, bbox_inches="tight")
                    plt.close()

                    # Plot the fits
                    mat.plot_data_fit()
                    plt.savefig(os.path.join(mat.plot_folder, f"{mat.name}_fits.png"), dpi=300, bbox_inches="tight")
                    plt.close()

                # Plot the interpolation
                mat.plot_interpolation()
                plt.savefig(
                    os.path.join(mat.plot_folder, f"{mat.name}_interpolation.png"), dpi=300, bbox_inches="tight"
                )
                plt.close()

                # Plot all fits
                mat.plot_all_fits()
                plt.savefig(os.path.join(mat.plot_folder, f"{mat.name}_all_fits.png"), dpi=300, bbox_inches="tight")
                plt.close()

                # Create the csv file of fits
                mat_to_csv(mat)
                mat.print_refs()
        except Exception as e:
            print(f"Error updating material {material}: {e}")
            continue
        with open(os.path.join(mat.folder, "material.pkl"), "wb") as f:
            pickle.dump(mat, f)

    mat_list = [
        d for d in os.listdir(lib_folder) if os.path.isdir(os.path.join(lib_folder, d))
    ]
    # Lastly, we want to make the overall compilation files
    curated_mat_list = [
        "Aluminum_1100",
        "Beryllium_Copper",
        "CFRP",
        "Cu_OFHC_RRR50",
        "G10_parent",
        "Glass_FabricPolyester_He_warp",
        "Graphite",
        "Inconel_718",
        "Invar_Fe36Ni",
        "Iron",
        "Kapton",
        "Ketron",
        "Kevlar",
        "Lead",
        "Macor",
        "Manganin",
        "Molybdenum",
        "MylarPET",
        "NbTi",
        "Nichrome",
        "Nickel_Steel_Fe_2.25_Ni",
        "Nylon",
        "Phosbronze",
        "Platinum",
        "Polystyrene_2.0_lbft3",
        "Polyurethane_2.0_lbft3_CO2",
        "PVC_1.25_lbft3_air",
        "Stainless_Steel",
        "Teflon",
        "Ti6Al4V",
        "Titanium_15333",
        "Torlon",
        "Tungsten",
        "VESPEL",
    ]
    # The chosen fit for a given material will be the fit with the largest temperature range
    compilation_fits = []
    curated_comp_fits = []
    for material in mat_list:
        try:
            # Load the material from the pickle file
            with open(os.path.join(lib_folder, material, "material.pkl"), "rb") as f:
                mat = pickle.load(f)
            if len(mat.fits) == 0:
                print(
                    f"Material {material} has no fits, skipping compilation file creation."
                )
                continue
            # Find the fit with the largest temperature range
            best_fit = max(mat.fits, key=lambda fit: fit.range[1] - fit.range[0])
            compilation_fits.append(best_fit)
            if material in curated_mat_list:
                curated_comp_fits.append(best_fit)
        except FileNotFoundError:
            print(f"Material : '{material}' is missing a Material class pickle file. If this material is a parent folder then this can likely be ignored.")
    # Save the compilation fits to a csv
    # remove old compilation files
    all_files = os.listdir(os.path.dirname(this_dir))
    exist_files = [file for file in all_files if file.startswith("tc_compilation")]
    for file in exist_files:
        os.remove(os.path.join(os.path.dirname(this_dir), file))
    general_comp_file = os.path.join(
        os.path.dirname(this_dir),
        f"tc_compilation_allfits_{dt.now().strftime('%Y%m%d')}.csv",
    )
    fits_to_df(compilation_fits).to_csv(general_comp_file, index=False)

    # Let's also make a more curated compilation file
    curated_comp_file = os.path.join(
        os.path.dirname(this_dir),
        f"tc_compilation_curated_{dt.now().strftime('%Y%m%d')}.csv",
    )
    fits_to_df(curated_comp_fits).to_csv(curated_comp_file, index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Update material library.")
    parser.add_argument(
        "--matlist",
        nargs="*",
        help="List of materials to update. If not provided, all materials will be updated.",
    )

    args = parser.parse_args()
    main(mat_list=args.matlist)
