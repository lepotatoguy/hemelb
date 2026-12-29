# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

import wx

from ..Bindings.ObjectController import ObjectController
from ..Bindings.Translators import QuickTranslator
from ..Bindings.VtkObject import HasVtkObjectKeys
from ..Bindings.Mappers import SimpleWriteOnlyMapper
from .IoletListController import HasIoletListKeys
from .VectorController import HasVectorKeys

import pdb
import sys


class ProfileController(
    HasIoletListKeys, HasVectorKeys, HasVtkObjectKeys, ObjectController
):
    """Proxy for HlbGmyTool.Mode.Profile objects."""

    def __init__(self, delegate):
        ObjectController.__init__(self, delegate)
        self.DefineVectorKey("SeedPoint")

        self.DefineIoletListKey("Iolets")
        self.BindValue(
            "DefaultIoletRadius",
            SimpleWriteOnlyMapper(self.Iolets, "DefaultIoletRadius"),
        )

        self.DefineVtkObjectKey("StlReader")
        self.DefineVtkObjectKey("SideLengthCalculator")

        def trans(state):
            if state:
                return wx.WHITE
            return wx.Colour(255, 128, 128)

        self.validColourer = QuickTranslator(trans, lambda x: False)
        return

    def Debug(self, ignored=None):
        """Drop into the debugger in the terminal the tool was started from."""
        if not StartedFromTerminal():
            # pdb would wait for input nobody can type, freezing the GUI.
            ShowMessage(
                "The debugger needs a terminal. Start hlb-gmy-gui from a terminal "
                "to use the DEBUG button.",
                wx.ICON_INFORMATION,
            )
            return
        pdb.set_trace()
        return

    def Generate(self, ignored=None):
        from ..scripts.cli import check_profile

        problems = check_profile(self.delegate)
        if problems:
            ShowMessage("Cannot generate:\n\n" + "\n".join(problems), wx.ICON_ERROR)
            return

        # Pop up the dialog
        dialog = wx.ProgressDialog(
            "Geometry generating",
            "Generating geometry, please wait for this window to close.",
        )
        dialog.Pulse()
        try:
            warnings = self.delegate.Generate()
        except Exception as err:
            ShowMessage("Generation failed:\n\n%s" % err, wx.ICON_ERROR)
            return
        finally:
            dialog.Destroy()
        if warnings:
            ShowMessage(
                "The geometry was generated, but check these inputs:\n\n"
                + "\n\n".join(warnings),
                wx.ICON_WARNING,
            )
        return

    def ChooseStl(self, ignored=None):
        dialog = wx.FileDialog(None, style=wx.FD_OPEN, wildcard="*.stl")

        if dialog.ShowModal() == wx.ID_OK:
            self.delegate.StlFile = dialog.GetPath()
            pass

        dialog.Destroy()
        return

    def ChooseOutputGeometryFile(self, ignored=None):
        dialog = wx.FileDialog(
            None, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT, wildcard="*.gmy"
        )

        if dialog.ShowModal() == wx.ID_OK:
            self.delegate.OutputGeometryFile = dialog.GetPath()
            pass

        dialog.Destroy()
        return

    def ChooseOutputXmlFile(self, ignored=None):
        dialog = wx.FileDialog(
            None, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT, wildcard="*.xml"
        )

        if dialog.ShowModal() == wx.ID_OK:
            self.delegate.OutputXmlFile = dialog.GetPath()
            pass

        dialog.Destroy()
        return

    def ChooseSaveFile(self, ignored=None):
        dialog = wx.FileDialog(
            None, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT, wildcard="*.pr2"
        )

        if dialog.ShowModal() == wx.ID_OK:
            try:
                self.delegate.Save(dialog.GetPath())
            except IOError as err:
                errDiag = wx.MessageDialog(
                    None,
                    "Cannot write profile file.\nMessage: " + str(err),
                    style=wx.OK | wx.ICON_ERROR,
                )
                errDiag.ShowModal()
            pass

        dialog.Destroy()
        return

    def LoadFromFile(self, ignored=None):
        dialog = wx.FileDialog(
            None,
            style=wx.FD_OPEN,
            wildcard="Geometry profiles (*.pr2;*.pro)|*.pr2;*.pro",
        )

        if dialog.ShowModal() == wx.ID_OK:
            try:
                from ..Model.Profile import Profile

                # Load into a fresh Profile first so a corrupt or unreadable
                # file cannot leave the live GUI state half-mutated.
                staged = Profile()
                staged.LoadFromFile(dialog.GetPath())
                # Detach the editor from the old iolet before replacing rows.
                self.Iolets.SelectedIndex = None
                self.delegate.CloneFrom(staged)
                if hasattr(self, "Pipeline"):
                    # Fit after all iolets have loaded, so the previous profile's
                    # planes do not determine the new geometry's camera bounds.
                    self.Pipeline.delegate.ResetView()
            except Exception as err:
                ShowMessage("Cannot open profile:\n\n%s" % err, wx.ICON_ERROR)
            pass

        dialog.Destroy()
        return

    pass


def StartedFromTerminal():
    """True if standard input is a terminal, so pdb can read commands."""
    return sys.stdin is not None and sys.stdin.isatty()


def ShowMessage(text, icon):
    dialog = wx.MessageDialog(None, text, "HemeLB Setup Tool", style=wx.OK | icon)
    dialog.ShowModal()
    dialog.Destroy()
