const path = require('path');

module.exports = {
  mode: 'production',
  entry: {
    webmail: './static/webmail-app.jsx',
  },
  output: {
    filename: '[name].js',
    path: path.resolve(__dirname, 'static/dist'),
  },
  optimization: {
    minimize: true,
    usedExports: true,
  },
  performance: {
    maxEntrypointSize: 512000,
    maxAssetSize: 512000,
  },
  module: {
    rules: [
      {
        test: /\.jsx?$/,
        exclude: /node_modules/,
        use: {
          loader: 'babel-loader',
          options: {
            presets: [
              '@babel/preset-env',
              ['@babel/preset-react', { runtime: 'automatic' }],
            ],
          },
        },
      },
      {
        test: /\.css$/,
        use: ['style-loader', 'css-loader'],
      },
    ],
  },
  resolve: {
    extensions: ['.js', '.jsx'],
  },
  devtool: 'source-map',
};
