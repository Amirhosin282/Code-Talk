Code Talk uses the Vazirmatn font for Persian/Arabic text.

The font is not redistributed in this source archive. Install the font from its
official project (SIL Open Font License) and copy the regular TTF file here as:

  assets/fonts/Vazirmatn-Regular.ttf

Official project: https://github.com/rastikerdar/vazirmatn

On Arch Linux, install the package available in your preferred AUR helper, then
locate the regular TTF with:

  yay -S vazirmatn-fonts
  fc-match -f '%{file}\n' Vazirmatn

Copy that file to this directory using the filename above, then run Code Talk.
